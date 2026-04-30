"""
文件说明：外围风向历史快照服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
import random  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。
import time  # 导入依赖模块或业务对象，供后续代码使用。
from datetime import datetime, time as dt_time, timedelta, timezone  # 导入依赖模块或业务对象，供后续代码使用。
from io import StringIO  # 导入依赖模块或业务对象，供后续代码使用。
from typing import Any  # 导入依赖模块或业务对象，供后续代码使用。
from zoneinfo import ZoneInfo  # 导入依赖模块或业务对象，供后续代码使用。

import akshare as ak  # 导入依赖模块或业务对象，供后续代码使用。
import pandas as pd  # 导入依赖模块或业务对象，供后续代码使用。
import requests  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, select  # 导入依赖模块或业务对象，供后续代码使用。

from app.database import engine  # 导入依赖模块或业务对象，供后续代码使用。
from app.models.tables import (  # 导入依赖模块或业务对象，供后续代码使用。
    DailyLimitUp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DailySector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonSector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    DragonTiger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ExternalWindSnapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    StockThemeAnalysisCache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    TradeCalendar, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.llm_clients import (  # 导入依赖模块或业务对象，供后续代码使用。
    HAS_TAVILY_API_KEY, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LONGCAT_API_KEY, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LONGCAT_MAX_TOKENS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    LONGCAT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _call_longcat_chat, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _extract_json_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _extract_longcat_content, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _search_tavily_news, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.services.stock_theme_analysis import (  # 导入依赖模块或业务对象，供后续代码使用。
    build_stock_theme_analysis_bundle, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    rebuild_external_catalyst_cache, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_key_matches_rule, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_parent_key, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.utils.date_utils import get_next_trade_day, get_prev_trade_day, is_trade_day, resolve_date  # 导入依赖模块或业务对象，供后续代码使用。

logger = logging.getLogger("service.external_wind_archive") # 设置 logger，保存后续处理需要使用的值。

ARCHIVE_VERSION = "external_wind_archive_v5" # 设置 ARCHIVE_VERSION，保存后续处理需要使用的值。
BEIJING_TZ = timezone(timedelta(hours=8)) # 设置 BEIJING_TZ，保存后续处理需要使用的值。
NEW_YORK_TZ = ZoneInfo("America/New_York") # 设置 NEW_YORK_TZ，保存后续处理需要使用的值。
TIME_FMT = "%Y-%m-%d %H:%M:%S" # 设置 TIME_FMT，保存后续处理需要使用的值。
A_SHARE_CLOSE_CUTOFF = dt_time(hour=15, minute=5) # 设置 A_SHARE_CLOSE_CUTOFF，保存后续处理需要使用的值。
EXTERNAL_COLLECTION_DELAY_MINUTES = 30 # 设置 EXTERNAL_COLLECTION_DELAY_MINUTES，保存后续处理需要使用的值。
EXTERNAL_ANALYSIS_DEADLINE = dt_time(hour=7, minute=30) # 设置 EXTERNAL_ANALYSIS_DEADLINE，保存后续处理需要使用的值。
EXTERNAL_BASE_RETRY_INTERVAL_SECONDS = 15 * 60 # 设置 EXTERNAL_BASE_RETRY_INTERVAL_SECONDS，保存后续处理需要使用的值。
EXTERNAL_IDLE_INTERVAL_SECONDS = 30 * 60 # 设置 EXTERNAL_IDLE_INTERVAL_SECONDS，保存后续处理需要使用的值。
TRADINGVIEW_SECTOR_URL = "https://www.tradingview.com/markets/stocks-usa/sectorandindustry-sector/" # 设置 TRADINGVIEW_SECTOR_URL，保存后续处理需要使用的值。
TRADINGVIEW_INDUSTRY_URL = "https://www.tradingview.com/markets/stocks-usa/sectorandindustry-industry/" # 设置 TRADINGVIEW_INDUSTRY_URL，保存后续处理需要使用的值。
TRADINGVIEW_HEADERS = { # 设置 TRADINGVIEW_HEADERS，保存后续处理需要使用的值。
    "User-Agent": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    "Accept-Language": "en-US,en;q=0.9", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}
US_INDEX_SPECS: tuple[tuple[str, str], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".INX", "标普500"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".IXIC", "纳斯达克"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (".DJI", "道琼斯"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
EXTERNAL_LONGCAT_MAX_TOKENS = max(4500, min(9000, max(LONGCAT_MAX_TOKENS, 4500))) # 设置 EXTERNAL_LONGCAT_MAX_TOKENS，保存后续处理需要使用的值。
EXTERNAL_CLOSE_REPORT_MODEL = "LongCat-Flash-Chat" # 设置 EXTERNAL_CLOSE_REPORT_MODEL，保存后续处理需要使用的值。
EXTERNAL_CLOSE_REPORT_MAX_TOKENS = 3500 # 设置 EXTERNAL_CLOSE_REPORT_MAX_TOKENS，保存后续处理需要使用的值。
EXTERNAL_EVIDENCE_MAX_ITEMS = 36 # 设置 EXTERNAL_EVIDENCE_MAX_ITEMS，保存后续处理需要使用的值。
EXTERNAL_EVIDENCE_TOTAL_CHARS = 72000 # 设置 EXTERNAL_EVIDENCE_TOTAL_CHARS，保存后续处理需要使用的值。
EXTERNAL_EVIDENCE_PER_SOURCE_CHARS = 3600 # 设置 EXTERNAL_EVIDENCE_PER_SOURCE_CHARS，保存后续处理需要使用的值。

MAPPING_RULES: tuple[dict[str, Any], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {
        "key": "ai_compute", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme": "AI算力与电子链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "electronic technology", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "technology services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "electronic components", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "computer peripherals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "software", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "semiconductor", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "communication", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "internet", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "cloud", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "server", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "软件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "it服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "计算机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "电子", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "元件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "光学光电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "通信", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "pcb", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "半导体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "服务器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "sector_hint": "算力 / 软件 / PCB / 光模块 / 服务器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "advanced_manufacturing", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme": "高端制造与设备链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "producer manufacturing", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "industrial machinery", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "industrial services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "electronic production equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "aerospace", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "commercial services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "通用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "专用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "机械", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "自动化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "工业母机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "军工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "商业航天", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "电网设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "输变电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "sector_hint": "高端制造 / 机器人 / 工业母机 / 电网设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "energy_resources", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme": "能源与资源链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "energy minerals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "integrated oil", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "non-energy minerals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "utilities", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "materials", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "agricultural commodities/milling", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "石油", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "天然气", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "煤", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "化学", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "有色", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "资源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "电力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "油服", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "农化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "sector_hint": "油气 / 煤炭 / 化工 / 电力 / 资源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "consumer_retail", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme": "消费与零售链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "retail trade", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "food retail", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "food: major diversified", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "consumer durables", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "consumer non-durables", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "consumer services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "零售", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "商贸", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "食品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "饮料", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "家居", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "家电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "消费", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "旅游", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
        "sector_hint": "商贸零售 / 食品饮料 / 家居家电 / 可选消费", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "health_biotech", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme": "医药与生物科技链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_keywords": ("health technology", "biotechnology", "pharmaceuticals", "medical"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "a_share_sector_keywords": ("医药", "医疗", "器械", "创新药", "生物", "cro", "cxo"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector_hint": "创新药 / 医疗器械 / CRO / CXO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "transport_logistics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme": "交运与物流链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_keywords": ("transportation", "trucking", "logistics", "airlines", "shipping", "ports"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "a_share_sector_keywords": ("物流", "航运", "港口", "交通运输", "机场", "航空运输", "快递", "货运", "供应链"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector_hint": "物流 / 航运 / 港口 / 航空", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "key": "finance_china_assets", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "theme": "金融与中国资产链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_keywords": ("finance", "china adr", "china tech", "china assets", "hong kong"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "a_share_sector_keywords": ("证券", "多元金融", "互联网金融", "金融科技", "中字头"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector_hint": "券商 / 金融科技 / 中国资产", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
)

SPLIT_FAMILY_RULES: dict[str, tuple[dict[str, Any], ...]] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "ai_compute": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        {
            "key": "semiconductor_hardware", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "半导体与硬件链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "electronic technology", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "electronic components", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "computer peripherals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "semiconductor", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "server", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "hardware", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "半导体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "元件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "pcb", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "电子元件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "电子设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "消费电子", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "服务器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "光学光电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "显示器件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "半导体 / PCB / 电子硬件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "key": "communications_optics", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "通信与光模块链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "communication", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "network", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "telecom", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "optical", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "cloud", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "通信", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "光模块", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "通信设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "通信传输设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "cpo", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "光学光电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "通信 / 光模块 / 光通信", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "key": "software_services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "软件与算力服务链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "software", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "technology services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "internet", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "data center", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "cloud", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "软件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "it服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "计算机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "算力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "数据中心", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "行业应用软件", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "其他软件服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "软件 / IT服务 / 算力服务", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    ),
    "advanced_manufacturing": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        {
            "key": "power_grid_equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "电网设备链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "power equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "electrical equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "transformer", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "grid", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "cable", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "电网设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "输变电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "电线电缆", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "变压器", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "特高压", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "配电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "智能电网", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "电气设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "电网设备 / 输变电 / 特高压", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "key": "general_equipment_automation", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "通用设备与自动化链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "producer manufacturing", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "industrial machinery", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "industrial services", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "robot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "automation", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "machine tool", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "通用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "工业母机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "机器人", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "自动化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "机床", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "其他通用机械", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "机械设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "通用设备 / 工业母机 / 自动化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "key": "special_equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "专用设备链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "electronic production equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "specialty industrial machinery", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "production equipment", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "fabrication", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "专用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "专用机械", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "其他专用机械", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "纺织服装机械", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "锂电设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "光伏设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "专用设备 / 生产设备 / 纺织机械", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "key": "aerospace_defense", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "军工与商业航天链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "aerospace", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "defense", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "aircraft", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "space", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "satellite", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "军工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "商业航天", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "航空", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "发动机", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "国防", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "船舶", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "军工 / 商业航天 / 航空装备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    ),
    "energy_resources": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        {
            "key": "oil_gas_power", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "油气与公用事业链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "energy minerals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "integrated oil", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "utilities", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "oil", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "gas", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "pipeline", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "石油", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "天然气", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "煤", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "油服", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "电力", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "火电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "水电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "新能源发电", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "油气 / 煤炭 / 电力 / 公用事业", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "key": "chemicals_materials", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "化工与资源材料链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "materials", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "non-energy minerals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "chemicals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "steel", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "copper", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "aluminum", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "化学", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "有色", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "资源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "化学原料", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "化学制品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "化学新材料", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "化工 / 有色 / 资源材料", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "key": "agriculture_fertilizer", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "theme": "农化与农业资源链", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "agricultural commodities/milling", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "agricultural chemicals", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "fertilizer", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "grain", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "a_share_sector_keywords": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "农化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "化肥", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "农药", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "种植业", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "农化制品", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "复合肥", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "氮肥", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ),
            "sector_hint": "农化 / 化肥 / 农业资源", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    ),
}

REASON_SIGNAL_RULES: tuple[dict[str, Any], ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    {
        "signals": ("算力", "AI", "DeepSeek"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "deepseek", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "deepseek-r1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "deepseek-v3", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "大模型", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "模型训练", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "智能体", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "ai调用", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    },
    {
        "signals": ("数据中心", "算力"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("数据中心", "智算中心", "算电协同", "idc", "机房"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("光模块", "CPO"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("光模块", "cpo", "共封装光学", "硅光", "800g", "1.6t", "400g", "eml", "tfln"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("PCB",), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("pcb", "覆铜板", "电子布", "玻璃纤维纱线", "玻纤纱", "e-glass"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("电网设备",), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("电网设备", "智能电网", "特高压", "输变电", "变压器", "开关柜", "电线电缆", "海缆", "配电"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("工业母机",), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("工业母机", "机床", "五轴联动", "数控机床", "机床设备"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("机器人", "自动化"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("机器人", "机械臂", "自动化", "工业自动化", "智能制造"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("专用设备", "纺织机械"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("专用设备", "纺织机械", "生产设备", "锂电设备", "光伏设备"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("商业航天",), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("商业航天", "航天", "卫星", "火箭", "低轨"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("军工", "航空动力"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("军工", "军工资质", "国防", "无人装备", "无人机", "航空动力", "航空发动机", "军工电子"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("光伏设备", "储能"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("光伏", "topcon", "储能", "逆变器", "组件", "电池片"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("油气",), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("石油", "油气", "天然气", "油服", "原油", "煤炭", "煤矿"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("化工", "化学原料"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("化工", "化学原料", "化学制品", "化纤"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("农化", "农业"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("农化", "化肥", "农药", "钾肥", "磷肥", "粮食", "玉米", "种植"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("创新药", "生物科技"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("创新药", "biotech", "生物科技", "药物", "cro", "cxo", "医疗器械"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("光学光电",), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("光学光电", "显示器", "显示器件", "面板", "光电"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("云服务",), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("云服务", "云计算"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    {
        "signals": ("物流", "交通运输"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "aliases": ("物流", "国际物流", "快递", "货运", "客运", "航运", "港口", "机场", "航空运输"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
)

NON_SECTOR_REASON_KEYWORDS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "业绩", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "扭亏", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "增长", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "高增", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "预增", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "预亏", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "回购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "增持", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "减持", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "国资改革", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "国企改革", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "资产置换", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "资产注入", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "并购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "重组", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "定增", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "收购", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "公告", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "摘帽", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "复牌", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "外销", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "订单", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "龙头", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "预期", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "连锁", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "合作", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "签约", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "中标", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "注销", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "互动易", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "大奖赛", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)

GENERIC_SECTOR_LABELS: set[str] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "通用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "专用设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电气设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "电子设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "机械设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "基础化工", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "化学原料", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "信息技术", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "软件开发", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "交通运输", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "交运设备", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "汽车", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}

_archive_lock = asyncio.Lock() # 设置 _archive_lock，保存后续处理需要使用的值。
_ak_lock = asyncio.Lock() # 设置 _ak_lock，保存后续处理需要使用的值。
_ak_last_at = 0.0 # 设置 _ak_last_at，保存后续处理需要使用的值。
ARCHIVE_STATE_PENDING = "pending" # 设置 ARCHIVE_STATE_PENDING，保存后续处理需要使用的值。
ARCHIVE_STATE_COLLECTING = "collecting" # 设置 ARCHIVE_STATE_COLLECTING，保存后续处理需要使用的值。
ARCHIVE_STATE_READY = "ready_for_analysis" # 设置 ARCHIVE_STATE_READY，保存后续处理需要使用的值。
ARCHIVE_STATE_READY_FORCED = "ready_for_analysis_forced" # 设置 ARCHIVE_STATE_READY_FORCED，保存后续处理需要使用的值。
ARCHIVE_STATE_ANALYZING = "analyzing" # 设置 ARCHIVE_STATE_ANALYZING，保存后续处理需要使用的值。
ARCHIVE_STATE_COMPLETED = "completed" # 设置 ARCHIVE_STATE_COMPLETED，保存后续处理需要使用的值。
ANALYSIS_TRIGGER_COMPLETE = "complete" # 设置 ANALYSIS_TRIGGER_COMPLETE，保存后续处理需要使用的值。
ANALYSIS_TRIGGER_DEADLINE = "deadline" # 设置 ANALYSIS_TRIGGER_DEADLINE，保存后续处理需要使用的值。
ANALYSIS_TRIGGER_MANUAL = "manual_refresh" # 设置 ANALYSIS_TRIGGER_MANUAL，保存后续处理需要使用的值。
_EXTERNAL_REQUIRED_SECTION_KEYS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "us_indices", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "rates", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "us_sector_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "us_industry_snapshot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "a_share_reference_context", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)


def _now_bj() -> datetime:  # 定义 _now_bj 函数，把这段可复用处理逻辑集中封装。
    return datetime.now(BEIJING_TZ)  # 返回当前函数的处理结果或页面要渲染的结构。


def _blank_payload(trade_date: str = "") -> dict[str, Any]:  # 定义 _blank_payload 函数，把这段可复用处理逻辑集中封装。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "archive_version": ARCHIVE_VERSION, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "as_of": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "finalized": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "archive_state": ARCHIVE_STATE_PENDING, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "analysis_trigger": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "final_sync_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_generated_at": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_us_trade_date": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_sources": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "market_board_source": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_indices": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rates": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "fx": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "a_share_focus_date": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "a_share_context_ready": False, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "positive_mappings": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "negative_mappings": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "report_evidence": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "missing_sections": list(_EXTERNAL_REQUIRED_SECTION_KEYS), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _parse_bj_timestamp(value: Any) -> datetime | None:  # 定义 _parse_bj_timestamp 函数，把这段可复用处理逻辑集中封装。
    text = str(value or "").strip() # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return datetime.strptime(text, TIME_FMT).replace(tzinfo=BEIJING_TZ)  # 返回当前函数的处理结果或页面要渲染的结构。
    except ValueError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _retry_due(updated_at: Any, *, now_bj: datetime, retry_seconds: int) -> bool:  # 定义 _retry_due 函数，把这段可复用处理逻辑集中封装。
    stamp = _parse_bj_timestamp(updated_at) # 设置 stamp，保存后续处理需要使用的值。
    if stamp is None:  # 判断 stamp is None，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return (now_bj - stamp).total_seconds() >= retry_seconds  # 返回当前函数的处理结果或页面要渲染的结构。


def _payload_missing_sections(payload: dict[str, Any]) -> list[str]:  # 定义 _payload_missing_sections 函数，把这段可复用处理逻辑集中封装。
    normalized = _repair(payload or {}) # 设置 normalized，保存后续处理需要使用的值。
    missing: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。

    if len(_rows(normalized.get("us_indices"))) < len(US_INDEX_SPECS):  # 判断 len(_rows(normalized.get("us_indices"))) < len(US_INDEX_SPECS)，决定是否进入这个处理分支。
        missing.append("us_indices") # 调用这行代码对应的处理能力，推进当前业务流程。
    if len(_rows(normalized.get("rates"))) < 3:  # 判断 len(_rows(normalized.get("rates"))) < 3，决定是否进入这个处理分支。
        missing.append("rates") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not any(  # 判断 not any(，决定是否进入这个处理分支。
        _rows(normalized.get(key)) # 调用这行代码对应的处理能力，推进当前业务流程。
        for key in ("us_sector_winners", "us_sector_losers")  # 遍历数据集合，逐项执行同一套处理逻辑。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        missing.append("us_sector_snapshot") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not any(  # 判断 not any(，决定是否进入这个处理分支。
        _rows(normalized.get(key)) # 调用这行代码对应的处理能力，推进当前业务流程。
        for key in ("us_industry_winners", "us_industry_losers")  # 遍历数据集合，逐项执行同一套处理逻辑。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        missing.append("us_industry_snapshot") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not bool(normalized.get("a_share_context_ready")):  # 判断 not bool(normalized.get("a_share_context_ready"))，决定是否进入这个处理分支。
        missing.append("a_share_reference_context") # 调用这行代码对应的处理能力，推进当前业务流程。

    return missing  # 返回当前函数的处理结果或页面要渲染的结构。


def _archive_state(payload: dict[str, Any] | None) -> str:  # 定义 _archive_state 函数，把这段可复用处理逻辑集中封装。
    if not isinstance(payload, dict):  # 判断 not isinstance(payload, dict)，决定是否进入这个处理分支。
        return ARCHIVE_STATE_PENDING  # 返回当前函数的处理结果或页面要渲染的结构。
    state = str(payload.get("archive_state") or "").strip() # 设置 state，保存后续处理需要使用的值。
    if state:  # 判断 state，决定是否进入这个处理分支。
        return state  # 返回当前函数的处理结果或页面要渲染的结构。
    return ARCHIVE_STATE_COMPLETED if bool(payload.get("finalized")) else ARCHIVE_STATE_PENDING  # 返回当前函数的处理结果或页面要渲染的结构。


def _snapshot_matches_cycle(payload: dict[str, Any], *, us_trade_date: str) -> bool:  # 定义 _snapshot_matches_cycle 函数，把这段可复用处理逻辑集中封装。
    stored_us_trade_date = str(payload.get("us_close_report_us_trade_date") or "").strip() # 设置 stored_us_trade_date，保存后续处理需要使用的值。
    stored_version = str(payload.get("archive_version") or "").strip() # 设置 stored_version，保存后续处理需要使用的值。
    return stored_us_trade_date == us_trade_date and stored_version == ARCHIVE_VERSION  # 返回当前函数的处理结果或页面要渲染的结构。


def _inspect_analysis_integrity(trade_date: str, payload: dict[str, Any]) -> dict[str, Any]:  # 定义 _inspect_analysis_integrity 函数，把这段可复用处理逻辑集中封装。
    normalized = _normalize_payload( # 设置 normalized，保存后续处理需要使用的值。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        finalized=bool(payload.get("finalized")), # 设置 finalized，保存后续处理需要使用的值。
    )
    integrity_issues: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    report_present = bool(str(normalized.get("us_close_report") or "").strip()) # 设置 report_present，保存后续处理需要使用的值。
    mapping_present = bool( # 设置 mapping_present，保存后续处理需要使用的值。
        _rows(normalized.get("positive_mappings")) or _rows(normalized.get("negative_mappings")) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    focus_trade_date = str(normalized.get("a_share_focus_date") or _strict_prev_trade_day(trade_date)) # 设置 focus_trade_date，保存后续处理需要使用的值。
    final_sync_at = str( # 设置 final_sync_at，保存后续处理需要使用的值。
        normalized.get("final_sync_at") # 调用这行代码对应的处理能力，推进当前业务流程。
        or normalized.get("us_close_report_generated_at") # 调用这行代码对应的处理能力，推进当前业务流程。
        or "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ).strip() # 调用这行代码对应的处理能力，推进当前业务流程。

    expected_count = 0 # 设置 expected_count，保存后续处理需要使用的值。
    cached_count = 0 # 设置 cached_count，保存后续处理需要使用的值。
    ready_count = 0 # 设置 ready_count，保存后续处理需要使用的值。
    if focus_trade_date:  # 判断 focus_trade_date，决定是否进入这个处理分支。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            limit_codes = { # 设置 limit_codes，保存后续处理需要使用的值。
                str(code or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
                for code in session.exec(  # 遍历数据集合，逐项执行同一套处理逻辑。
                    select(DailyLimitUp.code).where(DailyLimitUp.date == focus_trade_date)  # 执行数据库查询，读取后续接口或计算需要的数据。
                ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
                if str(code or "").strip()  # 判断 str(code or "").strip()，决定是否进入这个处理分支。
            }
            cache_rows = list( # 设置 cache_rows，保存后续处理需要使用的值。
                session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
                    select(StockThemeAnalysisCache).where(  # 执行数据库查询，读取后续接口或计算需要的数据。
                        StockThemeAnalysisCache.trade_date == focus_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                ).all() # 调用这行代码对应的处理能力，推进当前业务流程。
            )

        expected_count = len(limit_codes) # 设置 expected_count，保存后续处理需要使用的值。
        latest_by_code: dict[str, StockThemeAnalysisCache] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in cache_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
            code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
            if not code or code not in limit_codes:  # 判断 not code or code not in limit_codes，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            current = latest_by_code.get(code) # 设置 current，保存后续处理需要使用的值。
            if current is None or str(row.updated_at or "") >= str(current.updated_at or ""):  # 判断 current is None or str(row.updated_at or "") >= str(current.updated_at or "")，决定是否进入这个处理分支。
                latest_by_code[code] = row # 执行当前语句，完成该位置对应的数据处理或流程控制。

        cached_count = len(latest_by_code) # 设置 cached_count，保存后续处理需要使用的值。
        for row in latest_by_code.values():  # 遍历数据集合，逐项执行同一套处理逻辑。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                cache_payload = json.loads(row.payload or "{}") # 设置 cache_payload，保存后续处理需要使用的值。
            except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if not isinstance(cache_payload, dict):  # 判断 not isinstance(cache_payload, dict)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if str(cache_payload.get("version") or "") != "stock_theme_analysis_v1":  # 判断 str(cache_payload.get("version") or "") != "stock_theme_analysis_v1"，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if str(cache_payload.get("mode") or "").strip() != "external":  # 判断 str(cache_payload.get("mode") or "").strip() != "external"，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            updated_at = str(row.updated_at or "").strip() # 设置 updated_at，保存后续处理需要使用的值。
            if final_sync_at and updated_at and updated_at < final_sync_at:  # 判断 final_sync_at and updated_at and updated_at < final_sync_at，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ready_count += 1 # 执行当前语句，完成该位置对应的数据处理或流程控制。

    catalyst_supplement_complete = expected_count <= 0 or ready_count >= expected_count # 设置 catalyst_supplement_complete，保存后续处理需要使用的值。

    if not report_present:  # 判断 not report_present，决定是否进入这个处理分支。
        integrity_issues.append("us_close_report") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not mapping_present:  # 判断 not mapping_present，决定是否进入这个处理分支。
        integrity_issues.append("a_share_mappings") # 调用这行代码对应的处理能力，推进当前业务流程。
    if not catalyst_supplement_complete:  # 判断 not catalyst_supplement_complete，决定是否进入这个处理分支。
        integrity_issues.append("catalyst_supplement") # 调用这行代码对应的处理能力，推进当前业务流程。

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "data_integrity_complete": not integrity_issues, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "integrity_issues": integrity_issues, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "report_present": report_present, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "mapping_present": mapping_present, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "catalyst_supplement_complete": catalyst_supplement_complete, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "catalyst_focus_date": focus_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "catalyst_expected_count": expected_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "catalyst_cached_count": cached_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "catalyst_ready_count": ready_count, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _safe_float(value: Any, default: float = 0.0) -> float:  # 定义 _safe_float 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return float(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _safe_int(value: Any, default: int = 0) -> int:  # 定义 _safe_int 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        return int(float(value))  # 返回当前函数的处理结果或页面要渲染的结构。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _clean_text(value: Any) -> str:  # 定义 _clean_text 函数，把这段可复用处理逻辑集中封装。
    return " ".join(str(value or "").replace("\xa0", " ").replace("\u202f", " ").split()).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _repair_text(text: str) -> str:  # 定义 _repair_text 函数，把这段可复用处理逻辑集中封装。
    value = str(text or "") # 设置 value，保存后续处理需要使用的值。
    if not any(0x80 <= ord(ch) <= 0xFF for ch in value):  # 判断 not any(0x80 <= ord(ch) <= 0xFF for ch in value)，决定是否进入这个处理分支。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        repaired = value.encode("latin1").decode("utf-8") # 设置 repaired，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return value  # 返回当前函数的处理结果或页面要渲染的结构。
    chinese_before = sum("\u4e00" <= ch <= "\u9fff" for ch in value) # 设置 chinese_before，保存后续处理需要使用的值。
    chinese_after = sum("\u4e00" <= ch <= "\u9fff" for ch in repaired) # 设置 chinese_after，保存后续处理需要使用的值。
    return repaired if chinese_after >= chinese_before else value  # 返回当前函数的处理结果或页面要渲染的结构。


def _repair(value: Any) -> Any:  # 定义 _repair 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, str):  # 判断 isinstance(value, str)，决定是否进入这个处理分支。
        return _repair_text(value)  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        return [_repair(item) for item in value]  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(value, dict):  # 判断 isinstance(value, dict)，决定是否进入这个处理分支。
        return {key: _repair(item) for key, item in value.items()}  # 返回当前函数的处理结果或页面要渲染的结构。
    return value  # 返回当前函数的处理结果或页面要渲染的结构。


def _rows(value: Any) -> list[dict[str, Any]]:  # 定义 _rows 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        return [item for item in value if isinstance(item, dict)]  # 返回当前函数的处理结果或页面要渲染的结构。
    if isinstance(value, dict):  # 判断 isinstance(value, dict)，决定是否进入这个处理分支。
        return [value]  # 返回当前函数的处理结果或页面要渲染的结构。
    return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _trim_text(value: Any, *, max_chars: int = 120) -> str:  # 定义 _trim_text 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(value) # 设置 text，保存后续处理需要使用的值。
    if len(text) <= max_chars:  # 判断 len(text) <= max_chars，决定是否进入这个处理分支。
        return text  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{text[: max_chars - 1].rstrip()}…"  # 返回当前函数的处理结果或页面要渲染的结构。


def _status(value: float) -> str:  # 定义 _status 函数，把这段可复用处理逻辑集中封装。
    if value > 0:  # 判断 value > 0，决定是否进入这个处理分支。
        return "up"  # 返回当前函数的处理结果或页面要渲染的结构。
    if value < 0:  # 判断 value < 0，决定是否进入这个处理分支。
        return "down"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "flat"  # 返回当前函数的处理结果或页面要渲染的结构。


def _signed(value: float, digits: int = 2, suffix: str = "") -> str:  # 定义 _signed 函数，把这段可复用处理逻辑集中封装。
    return f"{value:+.{digits}f}{suffix}"  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_pct_text(value: Any) -> float:  # 定义 _parse_pct_text 函数，把这段可复用处理逻辑集中封装。
    normalized = ( # 设置 normalized，保存后续处理需要使用的值。
        _clean_text(value) # 调用这行代码对应的处理能力，推进当前业务流程。
        .replace("−", "-") # 调用这行代码对应的处理能力，推进当前业务流程。
        .replace("–", "-") # 调用这行代码对应的处理能力，推进当前业务流程。
        .replace("—", "-") # 调用这行代码对应的处理能力，推进当前业务流程。
        .replace("﹣", "-") # 调用这行代码对应的处理能力，推进当前业务流程。
        .replace("－", "-") # 调用这行代码对应的处理能力，推进当前业务流程。
        .replace("%", "") # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    match = re.search(r"[-+]?\d+(?:\.\d+)?", normalized) # 设置 match，保存后续处理需要使用的值。
    return round(_safe_float(match.group(0), 0.0), 2) if match else 0.0  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_column(columns: list[str], *candidates: str) -> str:  # 定义 _pick_column 函数，把这段可复用处理逻辑集中封装。
    normalized = {column: _clean_text(column).lower() for column in columns} # 设置 normalized，保存后续处理需要使用的值。
    for candidate in candidates:  # 遍历数据集合，逐项执行同一套处理逻辑。
        target = _clean_text(candidate).lower() # 设置 target，保存后续处理需要使用的值。
        for column, current in normalized.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
            if current == target or target in current:  # 判断 current == target or target in current，决定是否进入这个处理分支。
                return column  # 返回当前函数的处理结果或页面要渲染的结构。
    raise KeyError(f"missing column for {candidates!r}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _market_label(value: Any) -> str:  # 定义 _market_label 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(value) # 设置 text，保存后续处理需要使用的值。
    return text.title() if text and text == text.lower() else text  # 返回当前函数的处理结果或页面要渲染的结构。


def _unique_strings(values: list[str]) -> list[str]:  # 定义 _unique_strings 函数，把这段可复用处理逻辑集中封装。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for raw in values:  # 遍历数据集合，逐项执行同一套处理逻辑。
        text = _clean_text(raw) # 设置 text，保存后续处理需要使用的值。
        if not text:  # 判断 not text，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key = text.lower() # 设置 key，保存后续处理需要使用的值。
        if key in seen:  # 判断 key in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(key) # 调用这行代码对应的处理能力，推进当前业务流程。
        result.append(text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return result  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_json_list(value: Any) -> list[str]:  # 定义 _parse_json_list 函数，把这段可复用处理逻辑集中封装。
    if isinstance(value, list):  # 判断 isinstance(value, list)，决定是否进入这个处理分支。
        return _unique_strings([str(item) for item in value if _clean_text(item)])  # 返回当前函数的处理结果或页面要渲染的结构。
    raw = _clean_text(value) # 设置 raw，保存后续处理需要使用的值。
    if not raw:  # 判断 not raw，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = json.loads(raw) # 设置 parsed，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        parsed = None # 设置 parsed，保存后续处理需要使用的值。
    if isinstance(parsed, list):  # 判断 isinstance(parsed, list)，决定是否进入这个处理分支。
        return _unique_strings([str(item) for item in parsed if _clean_text(item)])  # 返回当前函数的处理结果或页面要渲染的结构。
    return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_limitup_reason_labels(value: Any) -> list[str]:  # 定义 _parse_limitup_reason_labels 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(value) # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    head = text.split("|", 1)[1].strip() if "|" in text else text # 设置 head，保存后续处理需要使用的值。
    for marker in (" 1、", " 1.", " ①", " 据", " 公司", " 行业称", " 美国", " 中国", " 公告", " “", "\""):  # 遍历数据集合，逐项执行同一套处理逻辑。
        idx = head.find(marker) # 设置 idx，保存后续处理需要使用的值。
        if idx > 0:  # 判断 idx > 0，决定是否进入这个处理分支。
            head = head[:idx].strip() # 设置 head，保存后续处理需要使用的值。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    token = head.split(" ", 1)[0].strip("：:?,??;") # 设置 token，保存后续处理需要使用的值。
    if not token:  # 判断 not token，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    if token.startswith("公司所属行业为"):  # 判断 token.startswith("公司所属行业为")，决定是否进入这个处理分支。
        token = token.split("：", 1)[-1].split(":", 1)[-1].strip() # 设置 token，保存后续处理需要使用的值。
    parts = [ # 设置 parts，保存后续处理需要使用的值。
        _clean_text(part).strip("：:?,??;") # 调用这行代码对应的处理能力，推进当前业务流程。
        for part in re.split(r"[+／/、]", token)  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    labels = [part for part in parts if part and part not in {"涨停", "曾涨停"}] # 设置 labels，保存后续处理需要使用的值。
    return _unique_strings(labels[:6])  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_generic_sector_label(label: str) -> bool:  # 定义 _is_generic_sector_label 函数，把这段可复用处理逻辑集中封装。
    return _clean_text(label) in GENERIC_SECTOR_LABELS  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_sectorish_reason_label(label: str) -> bool:  # 定义 _is_sectorish_reason_label 函数，把这段可复用处理逻辑集中封装。
    label_text = _clean_text(label) # 设置 label_text，保存后续处理需要使用的值。
    if not label_text:  # 判断 not label_text，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    lowered = label_text.lower() # 设置 lowered，保存后续处理需要使用的值。
    if any(keyword.lower() in lowered for keyword in NON_SECTOR_REASON_KEYWORDS):  # 判断 any(keyword.lower() in lowered for keyword in NON_SECTOR_REASON_KEYWORDS)，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(token in label_text for token in ("订单", "合同", "回购", "签约", "中标", "大奖赛", "连锁", "互动易")):  # 判断 any(token in label_text for token in ("订单", "合同", "回购", "签约", "中标", "大奖赛", "连锁", "互动易"))，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if label_text.endswith(("龙头", "预期")):  # 判断 label_text.endswith(("龙头", "预期"))，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if re.search(r"\d", label_text) and any(token in label_text for token in ("订单", "合同", "大奖赛")):  # 判断 re.search(r"\d", label_text) and any(token in label_text for token in ("订单", "合同", "大奖赛"))，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    return True  # 返回当前函数的处理结果或页面要渲染的结构。


def _filter_sectorish_reason_labels(labels: list[str]) -> list[str]:  # 定义 _filter_sectorish_reason_labels 函数，把这段可复用处理逻辑集中封装。
    filtered: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for label in labels:  # 遍历数据集合，逐项执行同一套处理逻辑。
        label_text = _clean_text(label) # 设置 label_text，保存后续处理需要使用的值。
        if not label_text or not _is_sectorish_reason_label(label_text):  # 判断 not label_text or not _is_sectorish_reason_label(label_text)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        filtered.append(label_text) # 调用这行代码对应的处理能力，推进当前业务流程。
    return _unique_strings(filtered)  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_reason_signals(value: Any) -> list[str]:  # 定义 _extract_reason_signals 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(value) # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    lowered = text.lower() # 设置 lowered，保存后续处理需要使用的值。
    signals: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for rule in REASON_SIGNAL_RULES:  # 遍历数据集合，逐项执行同一套处理逻辑。
        aliases = [str(alias or "").strip().lower() for alias in rule.get("aliases", ())] # 设置 aliases，保存后续处理需要使用的值。
        if not aliases:  # 判断 not aliases，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if any(alias and alias in lowered for alias in aliases):  # 判断 any(alias and alias in lowered for alias in aliases)，决定是否进入这个处理分支。
            signals.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
                str(signal or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
                for signal in rule.get("signals", ())  # 遍历数据集合，逐项执行同一套处理逻辑。
                if str(signal or "").strip()  # 判断 str(signal or "").strip()，决定是否进入这个处理分支。
            )
    return _unique_strings(signals[:12])  # 返回当前函数的处理结果或页面要渲染的结构。


def _previous_weekday(date_text: str) -> str:  # 定义 _previous_weekday 函数，把这段可复用处理逻辑集中封装。
    current = datetime.strptime(date_text, "%Y-%m-%d") # 设置 current，保存后续处理需要使用的值。
    while True:  # 在条件成立期间持续执行循环处理。
        current -= timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
        if current.weekday() < 5:  # 判断 current.weekday() < 5，决定是否进入这个处理分支。
            return current.strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。


def _next_weekday(date_text: str) -> str:  # 定义 _next_weekday 函数，把这段可复用处理逻辑集中封装。
    current = datetime.strptime(date_text, "%Y-%m-%d") # 设置 current，保存后续处理需要使用的值。
    while True:  # 在条件成立期间持续执行循环处理。
        current += timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
        if current.weekday() < 5:  # 判断 current.weekday() < 5，决定是否进入这个处理分支。
            return current.strftime("%Y-%m-%d")  # 返回当前函数的处理结果或页面要渲染的结构。


def _latest_closed_us_trade_date(now_bj: datetime) -> str:  # 定义 _latest_closed_us_trade_date 函数，把这段可复用处理逻辑集中封装。
    now_ny = now_bj.astimezone(NEW_YORK_TZ) # 设置 now_ny，保存后续处理需要使用的值。
    today_ny = now_ny.strftime("%Y-%m-%d") # 设置 today_ny，保存后续处理需要使用的值。
    if now_ny.weekday() >= 5:  # 判断 now_ny.weekday() >= 5，决定是否进入这个处理分支。
        return _previous_weekday(today_ny)  # 返回当前函数的处理结果或页面要渲染的结构。
    if now_ny.time() >= dt_time(hour=16, minute=0):  # 判断 now_ny.time() >= dt_time(hour=16, minute=0)，决定是否进入这个处理分支。
        return today_ny  # 返回当前函数的处理结果或页面要渲染的结构。
    return _previous_weekday(today_ny)  # 返回当前函数的处理结果或页面要渲染的结构。


def _latest_closed_a_share_trade_date(now_bj: datetime) -> str:  # 定义 _latest_closed_a_share_trade_date 函数，把这段可复用处理逻辑集中封装。
    today = now_bj.strftime("%Y-%m-%d") # 设置 today，保存后续处理需要使用的值。
    if is_trade_day(today) and now_bj.time() >= A_SHARE_CLOSE_CUTOFF:  # 判断 is_trade_day(today) and now_bj.time() >= A_SHARE_CLOSE_CUTOFF，决定是否进入这个处理分支。
        return today  # 返回当前函数的处理结果或页面要渲染的结构。
    requested, actual = resolve_date(today) # 调用这行代码对应的处理能力，推进当前业务流程。
    if actual == requested and is_trade_day(today):  # 判断 actual == requested and is_trade_day(today)，决定是否进入这个处理分支。
        return _strict_prev_trade_day(today)  # 返回当前函数的处理结果或页面要渲染的结构。
    return actual  # 返回当前函数的处理结果或页面要渲染的结构。


def _strict_prev_trade_day(date_text: str) -> str:  # 定义 _strict_prev_trade_day 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(TradeCalendar, date_text) # 设置 row，保存后续处理需要使用的值。
        if row is not None and str(row.pre_date or "").strip():  # 判断 row is not None and str(row.pre_date or "").strip()，决定是否进入这个处理分支。
            return str(row.pre_date).strip()  # 返回当前函数的处理结果或页面要渲染的结构。
        fallback = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(TradeCalendar.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(TradeCalendar.is_open == True, TradeCalendar.date < date_text) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(TradeCalendar.date.desc()) # 调用这行代码对应的处理能力，推进当前业务流程。
            .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
        if fallback:  # 判断 fallback，决定是否进入这个处理分支。
            return str(fallback)  # 返回当前函数的处理结果或页面要渲染的结构。

    current = datetime.strptime(date_text, "%Y-%m-%d") - timedelta(days=1) # 设置 current，保存后续处理需要使用的值。
    for _ in range(31):  # 遍历数据集合，逐项执行同一套处理逻辑。
        candidate = current.strftime("%Y-%m-%d") # 设置 candidate，保存后续处理需要使用的值。
        if is_trade_day(candidate):  # 判断 is_trade_day(candidate)，决定是否进入这个处理分支。
            return candidate  # 返回当前函数的处理结果或页面要渲染的结构。
        current -= timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
    return get_prev_trade_day(date_text)  # 返回当前函数的处理结果或页面要渲染的结构。


def _strict_next_trade_day(date_text: str) -> str:  # 定义 _strict_next_trade_day 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(TradeCalendar, date_text) # 设置 row，保存后续处理需要使用的值。
        if row is not None and str(row.next_date or "").strip():  # 判断 row is not None and str(row.next_date or "").strip()，决定是否进入这个处理分支。
            return str(row.next_date).strip()  # 返回当前函数的处理结果或页面要渲染的结构。
        fallback = session.exec(  # 执行数据库查询，读取后续接口或计算需要的数据。
            select(TradeCalendar.date)  # 执行数据库查询，读取后续接口或计算需要的数据。
            .where(TradeCalendar.is_open == True, TradeCalendar.date > date_text) # 调用这行代码对应的处理能力，推进当前业务流程。
            .order_by(TradeCalendar.date.asc()) # 调用这行代码对应的处理能力，推进当前业务流程。
            .limit(1) # 调用这行代码对应的处理能力，推进当前业务流程。
        ).first() # 调用这行代码对应的处理能力，推进当前业务流程。
        if fallback:  # 判断 fallback，决定是否进入这个处理分支。
            return str(fallback)  # 返回当前函数的处理结果或页面要渲染的结构。

    current = datetime.strptime(date_text, "%Y-%m-%d") + timedelta(days=1) # 设置 current，保存后续处理需要使用的值。
    for _ in range(31):  # 遍历数据集合，逐项执行同一套处理逻辑。
        candidate = current.strftime("%Y-%m-%d") # 设置 candidate，保存后续处理需要使用的值。
        if is_trade_day(candidate):  # 判断 is_trade_day(candidate)，决定是否进入这个处理分支。
            return candidate  # 返回当前函数的处理结果或页面要渲染的结构。
        current += timedelta(days=1) # 调用这行代码对应的处理能力，推进当前业务流程。
    fallback = get_next_trade_day(date_text) # 设置 fallback，保存后续处理需要使用的值。
    return fallback if fallback != date_text else _next_weekday(date_text)  # 返回当前函数的处理结果或页面要渲染的结构。


def _collection_start_at(us_trade_date: str) -> datetime:  # 定义 _collection_start_at 函数，把这段可复用处理逻辑集中封装。
    stamp_ny = datetime.strptime(f"{us_trade_date} 16:00:00", "%Y-%m-%d %H:%M:%S").replace( # 设置 stamp_ny，保存后续处理需要使用的值。
        tzinfo=NEW_YORK_TZ # 设置 tzinfo，保存后续处理需要使用的值。
    )
    return stamp_ny.astimezone(BEIJING_TZ) + timedelta(minutes=EXTERNAL_COLLECTION_DELAY_MINUTES)  # 返回当前函数的处理结果或页面要渲染的结构。


def _analysis_deadline_at(trade_date: str) -> datetime:  # 定义 _analysis_deadline_at 函数，把这段可复用处理逻辑集中封装。
    return datetime.strptime(  # 返回当前函数的处理结果或页面要渲染的结构。
        f"{trade_date} {EXTERNAL_ANALYSIS_DEADLINE.strftime('%H:%M:%S')}", # 调用这行代码对应的处理能力，推进当前业务流程。
        "%Y-%m-%d %H:%M:%S", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ).replace(tzinfo=BEIJING_TZ) # 调用这行代码对应的处理能力，推进当前业务流程。


def _seconds_until(target: datetime, now_bj: datetime) -> int:  # 定义 _seconds_until 函数，把这段可复用处理逻辑集中封装。
    return max(60, int((target - now_bj).total_seconds()))  # 返回当前函数的处理结果或页面要渲染的结构。


def _explicit_trade_date(requested_date: str | None) -> str | None:  # 定义 _explicit_trade_date 函数，把这段可复用处理逻辑集中封装。
    raw = str(requested_date or "").strip() # 设置 raw，保存后续处理需要使用的值。
    if not raw or raw == "today":  # 判断 not raw or raw == "today"，决定是否进入这个处理分支。
        return None  # 返回当前函数的处理结果或页面要渲染的结构。
    _, actual = resolve_date(raw) # 调用这行代码对应的处理能力，推进当前业务流程。
    return actual  # 返回当前函数的处理结果或页面要渲染的结构。


async def _ak_call(func, tag: str):  # 定义 _ak_call 函数，把这段可复用处理逻辑集中封装。
    global _ak_last_at # 执行当前语句，完成该位置对应的数据处理或流程控制。
    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for attempt in range(3):  # 遍历数据集合，逐项执行同一套处理逻辑。
        async with _ak_lock: # 执行当前语句，完成该位置对应的数据处理或流程控制。
            wait = 1.2 - (time.time() - _ak_last_at) # 设置 wait，保存后续处理需要使用的值。
            if wait > 0:  # 判断 wait > 0，决定是否进入这个处理分支。
                await asyncio.sleep(wait + random.uniform(0.05, 0.2))  # 等待异步任务完成，再继续执行后面的逻辑。
            _ak_last_at = time.time() # 设置 _ak_last_at，保存后续处理需要使用的值。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            return await asyncio.to_thread(func)  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_error = exc # 设置 last_error，保存后续处理需要使用的值。
            if attempt == 2:  # 判断 attempt == 2，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            logger.warning("ak retry tag=%s attempt=%s error=%s", tag, attempt + 1, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            await asyncio.sleep((attempt + 1) * 1.2 + random.uniform(0.1, 0.3))  # 等待异步任务完成，再继续执行后面的逻辑。
    raise last_error or RuntimeError(f"ak call failed: {tag}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _fetch_html(url: str, *, tag: str) -> str:  # 定义 _fetch_html 函数，把这段可复用处理逻辑集中封装。
    last_error: Exception | None = None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for attempt in range(4):  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            response = requests.get(url, headers=TRADINGVIEW_HEADERS, timeout=(8, 18)) # 设置 response，保存后续处理需要使用的值。
            response.raise_for_status() # 调用这行代码对应的处理能力，推进当前业务流程。
            return response.text  # 返回当前函数的处理结果或页面要渲染的结构。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            last_error = exc # 设置 last_error，保存后续处理需要使用的值。
            if attempt == 3:  # 判断 attempt == 3，决定是否进入这个处理分支。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
            logger.warning("market board retry tag=%s attempt=%s error=%s", tag, attempt + 1, exc)  # 记录运行日志，用于观察流程状态和排查问题。
            time.sleep((attempt + 1) * 1.5 + random.uniform(0.1, 0.4)) # 调用这行代码对应的处理能力，推进当前业务流程。
    raise last_error or RuntimeError(f"fetch failed: {tag}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。


def _fetch_table(url: str, *, tag: str, label_column: str) -> pd.DataFrame:  # 定义 _fetch_table 函数，把这段可复用处理逻辑集中封装。
    tables = pd.read_html(StringIO(_fetch_html(url, tag=tag))) # 设置 tables，保存后续处理需要使用的值。
    for table in tables:  # 遍历数据集合，逐项执行同一套处理逻辑。
        columns = [_clean_text(column) for column in list(table.columns)] # 设置 columns，保存后续处理需要使用的值。
        lower_columns = [column.lower() for column in columns] # 设置 lower_columns，保存后续处理需要使用的值。
        if label_column.lower() in lower_columns and any("change" in column for column in lower_columns):  # 判断 label_column.lower() in lower_columns and any("change" in column for column in lower_columns)，决定是否进入这个处理分支。
            work = table.copy() # 设置 work，保存后续处理需要使用的值。
            work.columns = columns # 执行当前语句，完成该位置对应的数据处理或流程控制。
            return work  # 返回当前函数的处理结果或页面要渲染的结构。
    work = tables[0].copy() # 设置 work，保存后续处理需要使用的值。
    work.columns = [_clean_text(column) for column in list(work.columns)] # 调用这行代码对应的处理能力，推进当前业务流程。
    return work  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_sector_rows(df: pd.DataFrame) -> list[dict[str, Any]]:  # 定义 _build_sector_rows 函数，把这段可复用处理逻辑集中封装。
    columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
    sector_col = _pick_column(columns, "Sector") # 设置 sector_col，保存后续处理需要使用的值。
    change_col = _pick_column(columns, "Change %", "Change") # 设置 change_col，保存后续处理需要使用的值。
    market_cap_col = _pick_column(columns, "Market cap") # 设置 market_cap_col，保存后续处理需要使用的值。
    volume_col = _pick_column(columns, "Volume") # 设置 volume_col，保存后续处理需要使用的值。
    industries_col = _pick_column(columns, "Industries") # 设置 industries_col，保存后续处理需要使用的值。
    stocks_col = _pick_column(columns, "Stocks") # 设置 stocks_col，保存后续处理需要使用的值。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector = _market_label(row.get(sector_col)) # 设置 sector，保存后续处理需要使用的值。
        if not sector:  # 判断 not sector，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "sector": sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change_pct": _parse_pct_text(row.get(change_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "sample_size": 0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_name": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_ticker": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "leader_change_pct": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "market_cap": _clean_text(row.get(market_cap_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "volume": _clean_text(row.get(volume_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "industries": _safe_int(row.get(industries_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "stocks": _safe_int(row.get(stocks_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_name": "TradingView", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_url": TRADINGVIEW_SECTOR_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_industry_rows(df: pd.DataFrame) -> list[dict[str, Any]]:  # 定义 _build_industry_rows 函数，把这段可复用处理逻辑集中封装。
    columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
    industry_col = _pick_column(columns, "Industry") # 设置 industry_col，保存后续处理需要使用的值。
    sector_col = _pick_column(columns, "Sector") # 设置 sector_col，保存后续处理需要使用的值。
    change_col = _pick_column(columns, "Change %", "Change") # 设置 change_col，保存后续处理需要使用的值。
    market_cap_col = _pick_column(columns, "Market cap") # 设置 market_cap_col，保存后续处理需要使用的值。
    volume_col = _pick_column(columns, "Volume") # 设置 volume_col，保存后续处理需要使用的值。
    stocks_col = _pick_column(columns, "Stocks") # 设置 stocks_col，保存后续处理需要使用的值。

    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for _, row in df.iterrows():  # 遍历数据集合，逐项执行同一套处理逻辑。
        industry = _market_label(row.get(industry_col)) # 设置 industry，保存后续处理需要使用的值。
        if not industry:  # 判断 not industry，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "industry": industry, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sector": _market_label(row.get(sector_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "change_pct": _parse_pct_text(row.get(change_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "market_cap": _clean_text(row.get(market_cap_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "volume": _clean_text(row.get(volume_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "stock_count": _safe_int(row.get(stocks_col)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_name": "TradingView", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source_url": TRADINGVIEW_INDUSTRY_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _fetch_market_board_snapshot() -> dict[str, Any]:  # 定义 _fetch_market_board_snapshot 函数，把这段可复用处理逻辑集中封装。
    payload = { # 设置 payload，保存后续处理需要使用的值。
        "market_board_source": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        sectors = _build_sector_rows( # 设置 sectors，保存后续处理需要使用的值。
            _fetch_table(TRADINGVIEW_SECTOR_URL, tag="tv_sector", label_column="Sector") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        payload["us_sector_winners"] = sorted( # 调用这行代码对应的处理能力，推进当前业务流程。
            (item for item in sectors if item["change_pct"] > 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
            reverse=True, # 设置 reverse，保存后续处理需要使用的值。
        )[:8] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload["us_sector_losers"] = sorted( # 调用这行代码对应的处理能力，推进当前业务流程。
            (item for item in sectors if item["change_pct"] < 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        )[:8] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch tradingview sectors failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        industries = _build_industry_rows( # 设置 industries，保存后续处理需要使用的值。
            _fetch_table(TRADINGVIEW_INDUSTRY_URL, tag="tv_industry", label_column="Industry") # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        payload["us_industry_winners"] = sorted( # 调用这行代码对应的处理能力，推进当前业务流程。
            (item for item in industries if item["change_pct"] > 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
            reverse=True, # 设置 reverse，保存后续处理需要使用的值。
        )[:10] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload["us_industry_losers"] = sorted( # 调用这行代码对应的处理能力，推进当前业务流程。
            (item for item in industries if item["change_pct"] < 0), # 执行当前语句，完成该位置对应的数据处理或流程控制。
            key=lambda item: item["change_pct"], # 设置 key，保存后续处理需要使用的值。
        )[:10] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch tradingview industries failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。

    if (  # 判断 (，决定是否进入这个处理分支。
        payload["us_sector_winners"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or payload["us_sector_losers"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or payload["us_industry_winners"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        or payload["us_industry_losers"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload["market_board_source"] = "tradingview" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_us_indices() -> list[dict[str, Any]]:  # 定义 _fetch_us_indices 函数，把这段可复用处理逻辑集中封装。
    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for symbol, label in US_INDEX_SPECS:  # 遍历数据集合，逐项执行同一套处理逻辑。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            df = await _ak_call(lambda: ak.index_us_stock_sina(symbol=symbol), f"us_index_{symbol}") # 设置 df，保存后续处理需要使用的值。
            if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            latest = df.iloc[-1] # 设置 latest，保存后续处理需要使用的值。
            previous = df.iloc[-2] # 设置 previous，保存后续处理需要使用的值。
            close = _safe_float(latest.get("close")) # 设置 close，保存后续处理需要使用的值。
            prev_close = _safe_float(previous.get("close")) # 设置 prev_close，保存后续处理需要使用的值。
            if prev_close <= 0:  # 判断 prev_close <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            pct = (close / prev_close - 1.0) * 100 # 设置 pct，保存后续处理需要使用的值。
            rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "name": label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "value": f"{close:.2f}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "change": _signed(pct, 2, "%"), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "status": _status(pct), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "updated_at": str(latest.get("date") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                }
            )
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.warning("fetch us index failed symbol=%s error=%s", symbol, exc)  # 记录运行日志，用于观察流程状态和排查问题。
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_rates() -> list[dict[str, Any]]:  # 定义 _fetch_rates 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        df = await _ak_call(ak.bond_zh_us_rate, "bond_zh_us_rate") # 设置 df，保存后续处理需要使用的值。
        if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。

        columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
        date_col = _pick_column(columns, "日期") # 设置 date_col，保存后续处理需要使用的值。
        cn10_col = _pick_column(columns, "中国国债收益率10年") # 设置 cn10_col，保存后续处理需要使用的值。
        us10_col = _pick_column(columns, "美国国债收益率10年") # 设置 us10_col，保存后续处理需要使用的值。

        dates = pd.to_datetime(df[date_col], errors="coerce") # 设置 dates，保存后续处理需要使用的值。
        cn10_series = pd.to_numeric(df[cn10_col], errors="coerce") # 设置 cn10_series，保存后续处理需要使用的值。
        us10_series = pd.to_numeric(df[us10_col], errors="coerce") # 设置 us10_series，保存后续处理需要使用的值。
        spread_series = cn10_series - us10_series # 设置 spread_series，保存后续处理需要使用的值。

        def latest_pair(series: pd.Series) -> tuple[float, float, str] | None:  # 定义 latest_pair 函数，把这段可复用处理逻辑集中封装。
            valid = series.dropna() # 设置 valid，保存后续处理需要使用的值。
            if len(valid) < 2:  # 判断 len(valid) < 2，决定是否进入这个处理分支。
                return None  # 返回当前函数的处理结果或页面要渲染的结构。
            latest_index = valid.index[-1] # 设置 latest_index，保存后续处理需要使用的值。
            prev_index = valid.index[-2] # 设置 prev_index，保存后续处理需要使用的值。
            stamp = dates.loc[latest_index] if latest_index in dates.index else None # 设置 stamp，保存后续处理需要使用的值。
            stamp_text = str(stamp.date()) if stamp is not None and not pd.isna(stamp) else "" # 设置 stamp_text，保存后续处理需要使用的值。
            return float(valid.loc[latest_index]), float(valid.loc[prev_index]), stamp_text  # 返回当前函数的处理结果或页面要渲染的结构。

        cn_pair = latest_pair(cn10_series) # 设置 cn_pair，保存后续处理需要使用的值。
        us_pair = latest_pair(us10_series) # 设置 us_pair，保存后续处理需要使用的值。
        spread_pair = latest_pair(spread_series) # 设置 spread_pair，保存后续处理需要使用的值。
        if not cn_pair or not us_pair or not spread_pair:  # 判断 not cn_pair or not us_pair or not spread_pair，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。

        cn10, prev_cn10, cn_stamp = cn_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us10, prev_us10, us_stamp = us_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。
        spread, prev_spread, spread_stamp = spread_pair # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return [  # 返回当前函数的处理结果或页面要渲染的结构。
            {
                "name": "中国10Y", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{cn10:.2f}%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较昨{_signed((cn10 - prev_cn10) * 100, 1, 'bp')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status(cn10 - prev_cn10), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": cn_stamp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            {
                "name": "美国10Y", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{us10:.2f}%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较昨{_signed((us10 - prev_us10) * 100, 1, 'bp')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status(us10 - prev_us10), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": us_stamp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
            {
                "name": "中美10Y利差", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{spread:.2f}%", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较昨{_signed((spread - prev_spread) * 100, 1, 'bp')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status(spread - prev_spread), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": spread_stamp, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            },
        ]
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch rates failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。


async def _fetch_fx() -> list[dict[str, Any]]:  # 定义 _fetch_fx 函数，把这段可复用处理逻辑集中封装。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        df = await _ak_call(ak.currency_boc_safe, "currency_boc_safe") # 设置 df，保存后续处理需要使用的值。
        if df is None or len(df) < 2:  # 判断 df is None or len(df) < 2，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。
        columns = list(df.columns) # 设置 columns，保存后续处理需要使用的值。
        date_col = _pick_column(columns, "日期") # 设置 date_col，保存后续处理需要使用的值。
        usd_col = _pick_column(columns, "美元") # 设置 usd_col，保存后续处理需要使用的值。
        latest = df.iloc[-1] # 设置 latest，保存后续处理需要使用的值。
        previous = df.iloc[-2] # 设置 previous，保存后续处理需要使用的值。
        usd = _safe_float(latest.get(usd_col)) / 100 # 设置 usd，保存后续处理需要使用的值。
        prev_usd = _safe_float(previous.get(usd_col)) / 100 # 设置 prev_usd，保存后续处理需要使用的值。
        if prev_usd <= 0:  # 判断 prev_usd <= 0，决定是否进入这个处理分支。
            return []  # 返回当前函数的处理结果或页面要渲染的结构。
        delta = usd - prev_usd # 设置 delta，保存后续处理需要使用的值。
        pct = (usd / prev_usd - 1.0) * 100 # 设置 pct，保存后续处理需要使用的值。
        return [  # 返回当前函数的处理结果或页面要渲染的结构。
            {
                "name": "美元/人民币中间价", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "value": f"{usd:.4f}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "change": f"较昨{_signed(delta, 4)} ({_signed(pct, 2, '%')})", # 调用这行代码对应的处理能力，推进当前业务流程。
                "status": _status(delta), # 调用这行代码对应的处理能力，推进当前业务流程。
                "updated_at": str(latest.get(date_col) or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        ]
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("fetch fx failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。


def _load_snapshot(trade_date: str) -> tuple[ExternalWindSnapshot | None, dict[str, Any] | None]:  # 定义 _load_snapshot 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ExternalWindSnapshot, trade_date) # 设置 row，保存后续处理需要使用的值。
    if row is None:  # 判断 row is None，决定是否进入这个处理分支。
        return None, None  # 返回当前函数的处理结果或页面要渲染的结构。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        payload = json.loads(row.payload) if row.payload else {} # 设置 payload，保存后续处理需要使用的值。
    except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        payload = {} # 设置 payload，保存后续处理需要使用的值。
    return row, payload if isinstance(payload, dict) else {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _save_snapshot(trade_date: str, payload: dict[str, Any], finalized: bool) -> None:  # 定义 _save_snapshot 函数，把这段可复用处理逻辑集中封装。
    repaired = _normalize_payload(trade_date, payload, finalized=finalized) # 设置 repaired，保存后续处理需要使用的值。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        row = session.get(ExternalWindSnapshot, trade_date) # 设置 row，保存后续处理需要使用的值。
        if row is None:  # 判断 row is None，决定是否进入这个处理分支。
            row = ExternalWindSnapshot(trade_date=trade_date) # 设置 row，保存后续处理需要使用的值。
        row.as_of = str(repaired.get("as_of") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
        row.payload = json.dumps(repaired, ensure_ascii=False) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.finalized = bool(repaired.get("finalized")) # 调用这行代码对应的处理能力，推进当前业务流程。
        row.updated_at = _now_bj().strftime(TIME_FMT) # 调用这行代码对应的处理能力，推进当前业务流程。
        session.add(row)  # 把数据对象加入数据库会话，准备后续提交保存。
        session.commit()  # 提交数据库事务，让前面的新增或更新真正生效。


def _load_a_share_reference_context(trade_date: str) -> dict[str, Any]:  # 定义 _load_a_share_reference_context 函数，把这段可复用处理逻辑集中封装。
    with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
        sector_rows = list(session.exec(select(DailySector).where(DailySector.date == trade_date)).all())  # 执行数据库查询，读取后续接口或计算需要的数据。
        stock_rows = list(session.exec(select(DailyLimitUp).where(DailyLimitUp.date == trade_date)).all())  # 执行数据库查询，读取后续接口或计算需要的数据。
        dragon_rows = list(session.exec(select(DragonTiger).where(DragonTiger.date == trade_date)).all())  # 执行数据库查询，读取后续接口或计算需要的数据。
        dragon_sector_rows = list( # 设置 dragon_sector_rows，保存后续处理需要使用的值。
            session.exec(select(DragonSector).where(DragonSector.date == trade_date)).all()  # 执行数据库查询，读取后续接口或计算需要的数据。
        )

    sector_rows = sorted( # 设置 sector_rows，保存后续处理需要使用的值。
        sector_rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda row: ( # 设置 key，保存后续处理需要使用的值。
            _safe_int(row.limit_up_count), # 调用这行代码对应的处理能力，推进当前业务流程。
            _safe_float(row.total_seal_money), # 调用这行代码对应的处理能力，推进当前业务流程。
            _safe_float(row.net_inflow), # 调用这行代码对应的处理能力，推进当前业务流程。
        ),
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )
    sector_map = {str(row.sector_name or "").strip(): row for row in sector_rows if _clean_text(row.sector_name)} # 设置 sector_map，保存后续处理需要使用的值。
    dragon_score_map = {str(row.code or "").strip(): _safe_int(row.score) for row in dragon_rows} # 设置 dragon_score_map，保存后续处理需要使用的值。
    theme_bundle = build_stock_theme_analysis_bundle( # 设置 theme_bundle，保存后续处理需要使用的值。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        use_cache=False, # 设置 use_cache，保存后续处理需要使用的值。
        include_external_context=False, # 设置 include_external_context，保存后续处理需要使用的值。
        mode="close", # 设置 mode，保存后续处理需要使用的值。
    )

    dragon_sector_map: dict[str, list[str]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in dragon_sector_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
        if code:  # 判断 code，决定是否进入这个处理分支。
            dragon_sector_map[code] = _parse_json_list(row.sectors) # 调用这行代码对应的处理能力，推进当前业务流程。

    stocks: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in stock_rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        code = str(row.code or "").strip() # 设置 code，保存后续处理需要使用的值。
        concepts = _parse_json_list(row.concepts) # 设置 concepts，保存后续处理需要使用的值。
        dragon_sectors = dragon_sector_map.get(code, []) # 设置 dragon_sectors，保存后续处理需要使用的值。
        reason_labels = _parse_limitup_reason_labels(row.reason) # 设置 reason_labels，保存后续处理需要使用的值。
        reason_sector_labels = _filter_sectorish_reason_labels(reason_labels) # 设置 reason_sector_labels，保存后续处理需要使用的值。
        reason_signals = _extract_reason_signals(row.reason) # 设置 reason_signals，保存后续处理需要使用的值。
        tags = _unique_strings(reason_sector_labels + reason_signals + concepts + dragon_sectors) # 设置 tags，保存后续处理需要使用的值。
        primary_sector = "" # 设置 primary_sector，保存后续处理需要使用的值。
        for tag in _unique_strings(concepts + dragon_sectors + reason_sector_labels + reason_signals):  # 遍历数据集合，逐项执行同一套处理逻辑。
            if tag in sector_map:  # 判断 tag in sector_map，决定是否进入这个处理分支。
                primary_sector = tag # 设置 primary_sector，保存后续处理需要使用的值。
                break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if not primary_sector and concepts:  # 判断 not primary_sector and concepts，决定是否进入这个处理分支。
            primary_sector = concepts[0] # 设置 primary_sector，保存后续处理需要使用的值。
        if not primary_sector and reason_sector_labels:  # 判断 not primary_sector and reason_sector_labels，决定是否进入这个处理分支。
            primary_sector = reason_sector_labels[0] # 设置 primary_sector，保存后续处理需要使用的值。
        if not primary_sector and reason_signals:  # 判断 not primary_sector and reason_signals，决定是否进入这个处理分支。
            primary_sector = reason_signals[0] # 设置 primary_sector，保存后续处理需要使用的值。
        theme_analysis = theme_bundle.get(code, {}) # 设置 theme_analysis，保存后续处理需要使用的值。
        stocks.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "code": code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "name": str(row.name or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "board": _safe_int(row.board), # 调用这行代码对应的处理能力，推进当前业务流程。
                "amount": _safe_float(row.amount), # 调用这行代码对应的处理能力，推进当前业务流程。
                "float_val": _safe_float(row.float_val), # 调用这行代码对应的处理能力，推进当前业务流程。
                "turnover": _safe_float(row.turnover), # 调用这行代码对应的处理能力，推进当前业务流程。
                "seal_money": _safe_float(row.seal_money), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": str(row.reason or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason_labels": reason_labels, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_sector_labels": reason_sector_labels, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "reason_signals": reason_signals, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "concepts": concepts, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_sectors": dragon_sectors, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "tags": tags, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "primary_sector": primary_sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "dragon_score": _safe_int(dragon_score_map.get(code, 0)), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme_status": str(theme_analysis.get("theme_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "primary_theme_key": str(theme_analysis.get("primary_theme_key") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "primary_theme_label": str(theme_analysis.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "parent_theme_key": str(theme_analysis.get("parent_theme_key") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "secondary_theme_keys": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    str(item.get("key") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
                    for item in list(theme_analysis.get("secondary_themes") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if str(item.get("key") or "").strip()  # 判断 str(item.get("key") or "").strip()，决定是否进入这个处理分支。
                ],
                "company_evidence_score": _safe_int(theme_analysis.get("company_evidence_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "market_confirmation_score": _safe_int(theme_analysis.get("market_confirmation_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme_alignment_score": _safe_int(theme_analysis.get("theme_alignment_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "timing_role": str(theme_analysis.get("timing_role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_status": str(theme_analysis.get("leader_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "core_eligible": bool(theme_analysis.get("core_eligible")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme_note": str(theme_analysis.get("theme_note") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "driver_evidence": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    str(item.get("raw_text") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
                    for item in list(theme_analysis.get("driver_evidence_cards") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if str(item.get("raw_text") or "").strip()  # 判断 str(item.get("raw_text") or "").strip()，决定是否进入这个处理分支。
                ][:2], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sectors": sector_rows, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "sector_map": sector_map, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "stocks": stocks, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }


def _has_a_share_reference_context(ctx: dict[str, Any]) -> bool:  # 定义 _has_a_share_reference_context 函数，把这段可复用处理逻辑集中封装。
    return bool(list(ctx.get("sectors") or []) or list(ctx.get("stocks") or []))  # 返回当前函数的处理结果或页面要渲染的结构。


def _label_matches_rule(label: str, rule: dict[str, Any]) -> bool:  # 定义 _label_matches_rule 函数，把这段可复用处理逻辑集中封装。
    lowered = _clean_text(label).lower() # 设置 lowered，保存后续处理需要使用的值。
    return any(keyword in lowered for keyword in rule.get("us_keywords", ()))  # 返回当前函数的处理结果或页面要渲染的结构。


def _keyword_hit_count(text: str, keywords: tuple[str, ...] | list[str]) -> int:  # 定义 _keyword_hit_count 函数，把这段可复用处理逻辑集中封装。
    lowered = _clean_text(text).lower() # 设置 lowered，保存后续处理需要使用的值。
    return sum(1 for keyword in keywords if keyword and keyword in lowered)  # 返回当前函数的处理结果或页面要渲染的结构。


def _direction_strength(score: float) -> str:  # 定义 _direction_strength 函数，把这段可复用处理逻辑集中封装。
    if score >= 4.5:  # 判断 score >= 4.5，决定是否进入这个处理分支。
        return "强"  # 返回当前函数的处理结果或页面要渲染的结构。
    if score >= 2.5:  # 判断 score >= 2.5，决定是否进入这个处理分支。
        return "中"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "观察"  # 返回当前函数的处理结果或页面要渲染的结构。


def _mapping_us_rows(payload: dict[str, Any], *, direction: str) -> list[dict[str, Any]]:  # 定义 _mapping_us_rows 函数，把这段可复用处理逻辑集中封装。
    if direction == "positive":  # 判断 direction == "positive"，决定是否进入这个处理分支。
        sector_rows = [ # 设置 sector_rows，保存后续处理需要使用的值。
            {"kind": "sector", "label": str(row.get("sector") or ""), "change_pct": _safe_float(row.get("change_pct"), 0.0)} # 调用这行代码对应的处理能力，推进当前业务流程。
            for row in _rows(payload.get("us_sector_winners"))  # 遍历数据集合，逐项执行同一套处理逻辑。
        ]
        industry_rows = [ # 设置 industry_rows，保存后续处理需要使用的值。
            {"kind": "industry", "label": str(row.get("industry") or ""), "change_pct": _safe_float(row.get("change_pct"), 0.0)} # 调用这行代码对应的处理能力，推进当前业务流程。
            for row in _rows(payload.get("us_industry_winners"))  # 遍历数据集合，逐项执行同一套处理逻辑。
        ]
        return sector_rows + industry_rows  # 返回当前函数的处理结果或页面要渲染的结构。

    sector_rows = [ # 设置 sector_rows，保存后续处理需要使用的值。
        {"kind": "sector", "label": str(row.get("sector") or ""), "change_pct": _safe_float(row.get("change_pct"), 0.0)} # 调用这行代码对应的处理能力，推进当前业务流程。
        for row in _rows(payload.get("us_sector_losers"))  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    industry_rows = [ # 设置 industry_rows，保存后续处理需要使用的值。
        {"kind": "industry", "label": str(row.get("industry") or ""), "change_pct": _safe_float(row.get("change_pct"), 0.0)} # 调用这行代码对应的处理能力，推进当前业务流程。
        for row in _rows(payload.get("us_industry_losers"))  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    return sector_rows + industry_rows  # 返回当前函数的处理结果或页面要渲染的结构。


def _score_sector_row(row: DailySector) -> float:  # 定义 _score_sector_row 函数，把这段可复用处理逻辑集中封装。
    return (  # 返回当前函数的处理结果或页面要渲染的结构。
        _safe_float(row.limit_up_count) * 30 # 调用这行代码对应的处理能力，推进当前业务流程。
        + _safe_float(row.total_seal_money) / 1e8 # 调用这行代码对应的处理能力，推进当前业务流程。
        + _safe_float(row.net_inflow) / 1e8 # 调用这行代码对应的处理能力，推进当前业务流程。
    )


def _match_a_share_sector_rows(rule: dict[str, Any], ctx: dict[str, Any]) -> list[dict[str, Any]]:  # 定义 _match_a_share_sector_rows 函数，把这段可复用处理逻辑集中封装。
    matches: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in ctx.get("sectors", []):  # 遍历数据集合，逐项执行同一套处理逻辑。
        sector_name = str(row.sector_name or "").strip() # 设置 sector_name，保存后续处理需要使用的值。
        if not sector_name:  # 判断 not sector_name，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        text = " ".join([sector_name, str(row.catalyst or ""), str(row.logic or "")]) # 设置 text，保存后续处理需要使用的值。
        keyword_hits = _keyword_hit_count(text, tuple(rule.get("a_share_sector_keywords", ()))) # 设置 keyword_hits，保存后续处理需要使用的值。
        if keyword_hits <= 0:  # 判断 keyword_hits <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        matches.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "sector_name": sector_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "keyword_hits": keyword_hits, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "score": _score_sector_row(row) + keyword_hits * 120, # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
    return sorted(matches, key=lambda item: (item["keyword_hits"], item["score"]), reverse=True)  # 返回当前函数的处理结果或页面要渲染的结构。


def _match_a_share_sectors(rule: dict[str, Any], ctx: dict[str, Any]) -> list[str]:  # 定义 _match_a_share_sectors 函数，把这段可复用处理逻辑集中封装。
    return [item["sector_name"] for item in _match_a_share_sector_rows(rule, ctx)[:6]]  # 返回当前函数的处理结果或页面要渲染的结构。


def _stock_match_score(stock: dict[str, Any], rule: dict[str, Any], focus_sectors: list[str]) -> float:  # 定义 _stock_match_score 函数，把这段可复用处理逻辑集中封装。
    reason_text = str(stock.get("reason") or "") # 设置 reason_text，保存后续处理需要使用的值。
    reason_signal_text = " ".join(stock.get("reason_signals", [])) # 设置 reason_signal_text，保存后续处理需要使用的值。
    taxonomy_text = " ".join( # 设置 taxonomy_text，保存后续处理需要使用的值。
        [
            " ".join(stock.get("reason_sector_labels", [])), # 调用这行代码对应的处理能力，推进当前业务流程。
            reason_signal_text, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            " ".join(stock.get("tags", [])), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(stock.get("primary_sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        ]
    )
    keyword_hits = _keyword_hit_count( # 设置 keyword_hits，保存后续处理需要使用的值。
        " ".join([reason_text, reason_signal_text, taxonomy_text]), # 调用这行代码对应的处理能力，推进当前业务流程。
        tuple(rule.get("a_share_sector_keywords", ())), # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    taxonomy_hits = _keyword_hit_count(taxonomy_text, tuple(rule.get("a_share_sector_keywords", ()))) # 设置 taxonomy_hits，保存后续处理需要使用的值。
    reason_hits = _keyword_hit_count(reason_text, tuple(rule.get("a_share_sector_keywords", ()))) # 设置 reason_hits，保存后续处理需要使用的值。
    signal_hits = _keyword_hit_count(reason_signal_text, tuple(rule.get("a_share_sector_keywords", ()))) # 设置 signal_hits，保存后续处理需要使用的值。
    primary_sector = str(stock.get("primary_sector") or "") # 设置 primary_sector，保存后续处理需要使用的值。
    tag_sector_hit = any(str(tag or "").strip() in focus_sectors for tag in list(stock.get("tags", []) or [])) # 设置 tag_sector_hit，保存后续处理需要使用的值。
    sector_bonus = 2 if primary_sector in focus_sectors else (1 if tag_sector_hit else 0) # 设置 sector_bonus，保存后续处理需要使用的值。
    primary_theme_key = str(stock.get("primary_theme_key") or "") # 设置 primary_theme_key，保存后续处理需要使用的值。
    parent_theme_key = str(stock.get("parent_theme_key") or "") # 设置 parent_theme_key，保存后续处理需要使用的值。
    secondary_theme_keys = [str(item or "").strip() for item in list(stock.get("secondary_theme_keys") or [])] # 设置 secondary_theme_keys，保存后续处理需要使用的值。
    timing_role = str(stock.get("timing_role") or "") # 设置 timing_role，保存后续处理需要使用的值。
    rule_key = str(rule.get("key") or "") # 设置 rule_key，保存后续处理需要使用的值。
    rule_parent = theme_parent_key(rule_key) # 设置 rule_parent，保存后续处理需要使用的值。
    theme_match_bonus = 0.0 # 设置 theme_match_bonus，保存后续处理需要使用的值。
    if rule_parent:  # 判断 rule_parent，决定是否进入这个处理分支。
        if primary_theme_key == rule_key:  # 判断 primary_theme_key == rule_key，决定是否进入这个处理分支。
            theme_match_bonus += 44 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        elif rule_key in secondary_theme_keys:  # 判断 rule_key in secondary_theme_keys，决定是否进入这个处理分支。
            theme_match_bonus += 18 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    elif primary_theme_key and (  # 判断 primary_theme_key and (，决定是否进入这个处理分支。
        theme_key_matches_rule(primary_theme_key, rule_key) # 调用这行代码对应的处理能力，推进当前业务流程。
        or theme_key_matches_rule(parent_theme_key, rule_key) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        theme_match_bonus += 44 # 执行当前语句，完成该位置对应的数据处理或流程控制。
    elif any(theme_key_matches_rule(key, rule_key) for key in secondary_theme_keys):  # 判断 any(theme_key_matches_rule(key, rule_key) for key in secondary_theme_keys)，决定是否进入这个处理分支。
        theme_match_bonus += 22 # 执行当前语句，完成该位置对应的数据处理或流程控制。

    mismatch_penalty = 0.0 # 设置 mismatch_penalty，保存后续处理需要使用的值。
    if primary_theme_key and not theme_match_bonus and str(stock.get("theme_status") or "") == "known":  # 判断 primary_theme_key and not theme_match_bonus and str(stock.get("theme_status") or "") == "known"，决定是否进入这个处理分支。
        mismatch_penalty = 26 # 设置 mismatch_penalty，保存后续处理需要使用的值。

    if keyword_hits <= 0 and sector_bonus <= 0 and theme_match_bonus <= 0:  # 判断 keyword_hits <= 0 and sector_bonus <= 0 and theme_match_bonus <= 0，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    if focus_sectors and sector_bonus <= 0 and taxonomy_hits <= 0 and signal_hits <= 0 and reason_hits < 2 and theme_match_bonus <= 0:  # 判断 focus_sectors and sector_bonus <= 0 and taxonomy_hits <= 0 and signal_hits <= 0 and reason_hits < 2 and theme_match_bonus <= 0，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    if not focus_sectors and taxonomy_hits <= 0 and signal_hits <= 0 and reason_hits < 2 and theme_match_bonus <= 0:  # 判断 not focus_sectors and taxonomy_hits <= 0 and signal_hits <= 0 and reason_hits < 2 and theme_match_bonus <= 0，决定是否进入这个处理分支。
        return 0.0  # 返回当前函数的处理结果或页面要渲染的结构。
    role_bonus = 0.0 # 设置 role_bonus，保存后续处理需要使用的值。
    if theme_match_bonus > 0 and timing_role in {"leader", "core"}:  # 判断 theme_match_bonus > 0 and timing_role in {"leader", "core"}，决定是否进入这个处理分支。
        role_bonus = 10.0 # 设置 role_bonus，保存后续处理需要使用的值。
    elif theme_match_bonus > 0 and timing_role == "elastic":  # 判断 theme_match_bonus > 0 and timing_role == "elastic"，决定是否进入这个处理分支。
        role_bonus = 6.0 # 设置 role_bonus，保存后续处理需要使用的值。
    score = ( # 设置 score，保存后续处理需要使用的值。
        taxonomy_hits * 18 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + signal_hits * 16 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + reason_hits * 10 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + sector_bonus * 24 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + _safe_int(stock.get("board")) * 18 # 调用这行代码对应的处理能力，推进当前业务流程。
        + min(_safe_float(stock.get("seal_money")) / 1e8, 18) # 调用这行代码对应的处理能力，推进当前业务流程。
        + min(_safe_float(stock.get("amount")) / 1e8, 20) # 调用这行代码对应的处理能力，推进当前业务流程。
        + min(_safe_float(stock.get("turnover")), 18) # 调用这行代码对应的处理能力，推进当前业务流程。
        + _safe_int(stock.get("dragon_score")) * 0.2 # 调用这行代码对应的处理能力，推进当前业务流程。
        + theme_match_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        + role_bonus # 执行当前语句，完成该位置对应的数据处理或流程控制。
        - mismatch_penalty # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    return max(score, 0.0)  # 返回当前函数的处理结果或页面要渲染的结构。


def _rank_matched_stocks(rule: dict[str, Any], ctx: dict[str, Any], focus_sectors: list[str]) -> list[dict[str, Any]]:  # 定义 _rank_matched_stocks 函数，把这段可复用处理逻辑集中封装。
    ranked: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for stock in ctx.get("stocks", []):  # 遍历数据集合，逐项执行同一套处理逻辑。
        match_score = _stock_match_score(stock, rule, focus_sectors) # 设置 match_score，保存后续处理需要使用的值。
        if match_score > 0:  # 判断 match_score > 0，决定是否进入这个处理分支。
            ranked.append({**stock, "match_score": match_score}) # 调用这行代码对应的处理能力，推进当前业务流程。
    return sorted(  # 返回当前函数的处理结果或页面要渲染的结构。
        ranked, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key=lambda item: ( # 设置 key，保存后续处理需要使用的值。
            item["match_score"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            _safe_int(item.get("board")), # 调用这行代码对应的处理能力，推进当前业务流程。
            _safe_float(item.get("seal_money")), # 调用这行代码对应的处理能力，推进当前业务流程。
            _safe_float(item.get("amount")), # 调用这行代码对应的处理能力，推进当前业务流程。
        ),
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )


def _candidate_source_priority(source: str) -> int:  # 定义 _candidate_source_priority 函数，把这段可复用处理逻辑集中封装。
    value = str(source or "").strip() # 设置 value，保存后续处理需要使用的值。
    if value == "daily_sector":  # 判断 value == "daily_sector"，决定是否进入这个处理分支。
        return 6  # 返回当前函数的处理结果或页面要渲染的结构。
    if value.startswith("reason_sector"):  # 判断 value.startswith("reason_sector")，决定是否进入这个处理分支。
        return 5  # 返回当前函数的处理结果或页面要渲染的结构。
    if value.startswith("reason_signal"):  # 判断 value.startswith("reason_signal")，决定是否进入这个处理分支。
        return 4  # 返回当前函数的处理结果或页面要渲染的结构。
    if value.endswith("+sector"):  # 判断 value.endswith("+sector")，决定是否进入这个处理分支。
        return 3  # 返回当前函数的处理结果或页面要渲染的结构。
    if value == "tag":  # 判断 value == "tag"，决定是否进入这个处理分支。
        return 2  # 返回当前函数的处理结果或页面要渲染的结构。
    if value == "primary":  # 判断 value == "primary"，决定是否进入这个处理分支。
        return 1  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _merge_sector_candidate(  # 定义 _merge_sector_candidate 函数，把这段可复用处理逻辑集中封装。
    candidate_map: dict[str, dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    score: float, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    stock_code: str = "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> None: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    candidate_name = _clean_text(name) # 设置 candidate_name，保存后续处理需要使用的值。
    if not candidate_name:  # 判断 not candidate_name，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    normalized_score = round(float(score or 0.0), 2) # 设置 normalized_score，保存后续处理需要使用的值。
    entry = candidate_map.get(candidate_name) # 设置 entry，保存后续处理需要使用的值。
    if entry is None:  # 判断 entry is None，决定是否进入这个处理分支。
        entry = { # 设置 entry，保存后续处理需要使用的值。
            "name": candidate_name, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "score": normalized_score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "source": source, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "_support_codes": set(), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
        candidate_map[candidate_name] = entry # 执行当前语句，完成该位置对应的数据处理或流程控制。
    else:  # 处理上一个条件不成立时的备用逻辑。
        support_codes = entry.setdefault("_support_codes", set()) # 设置 support_codes，保存后续处理需要使用的值。
        if stock_code and stock_code not in support_codes:  # 判断 stock_code and stock_code not in support_codes，决定是否进入这个处理分支。
            bonus = min(normalized_score * 0.12, 36.0) # 设置 bonus，保存后续处理需要使用的值。
            entry["score"] = round(max(float(entry.get("score") or 0.0), normalized_score) + bonus, 2) # 调用这行代码对应的处理能力，推进当前业务流程。
        else:  # 处理上一个条件不成立时的备用逻辑。
            entry["score"] = round(max(float(entry.get("score") or 0.0), normalized_score), 2) # 调用这行代码对应的处理能力，推进当前业务流程。
        if _candidate_source_priority(source) > _candidate_source_priority(str(entry.get("source") or "")):  # 判断 _candidate_source_priority(source) > _candidate_source_priority(str(entry.get("source") or ""))，决定是否进入这个处理分支。
            entry["source"] = source # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if stock_code:  # 判断 stock_code，决定是否进入这个处理分支。
        entry.setdefault("_support_codes", set()).add(stock_code) # 调用这行代码对应的处理能力，推进当前业务流程。


def _finalize_sector_candidates(candidate_map: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _finalize_sector_candidates 函数，把这段可复用处理逻辑集中封装。
    finalized: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in candidate_map.values():  # 遍历数据集合，逐项执行同一套处理逻辑。
        support_codes = {str(code).strip() for code in set(item.pop("_support_codes", set())) if str(code).strip()} # 设置 support_codes，保存后续处理需要使用的值。
        support_count = len(support_codes) # 设置 support_count，保存后续处理需要使用的值。
        source = str(item.get("source") or "") # 设置 source，保存后续处理需要使用的值。
        sort_score = float(item.get("score") or 0.0) + support_count * 34 + _candidate_source_priority(source) * 14 # 设置 sort_score，保存后续处理需要使用的值。
        if source.startswith("reason"):  # 判断 source.startswith("reason")，决定是否进入这个处理分支。
            sort_score += 12 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if source != "daily_sector" and _is_generic_sector_label(str(item.get("name") or "")):  # 判断 source != "daily_sector" and _is_generic_sector_label(str(item.get("name") or ""))，决定是否进入这个处理分支。
            sort_score -= 40 # 执行当前语句，完成该位置对应的数据处理或流程控制。
        finalized.append({**item, "support_count": support_count, "_sort_score": round(sort_score, 2)}) # 调用这行代码对应的处理能力，推进当前业务流程。

    finalized.sort( # 调用这行代码对应的处理能力，推进当前业务流程。
        key=lambda item: (item.get("_sort_score", 0.0), item.get("support_count", 0), float(item.get("score") or 0.0)), # 设置 key，保存后续处理需要使用的值。
        reverse=True, # 设置 reverse，保存后续处理需要使用的值。
    )
    for item in finalized:  # 遍历数据集合，逐项执行同一套处理逻辑。
        item.pop("_sort_score", None) # 调用这行代码对应的处理能力，推进当前业务流程。
    return finalized  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_sector_candidate_pool(  # 定义 _build_sector_candidate_pool 函数，把这段可复用处理逻辑集中封装。
    rule: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ctx: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    matched_sector_rows: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ranked_stocks: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    candidate_map: dict[str, dict[str, Any]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_map = dict(ctx.get("sector_map") or {}) # 设置 sector_map，保存后续处理需要使用的值。
    keywords = tuple(rule.get("a_share_sector_keywords", ())) # 设置 keywords，保存后续处理需要使用的值。

    for item in matched_sector_rows[:8]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        name = str(item.get("sector_name") or "").strip() # 设置 name，保存后续处理需要使用的值。
        if not name:  # 判断 not name，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        _merge_sector_candidate(candidate_map, name, float(item.get("score") or 0.0), "daily_sector") # 调用这行代码对应的处理能力，推进当前业务流程。

    for stock in ranked_stocks[:12]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        stock_code = str(stock.get("code") or "").strip() # 设置 stock_code，保存后续处理需要使用的值。
        match_score = float(stock.get("match_score") or 0.0) # 设置 match_score，保存后续处理需要使用的值。
        seen_local: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
        reason_backed = False # 设置 reason_backed，保存后续处理需要使用的值。

        for tag, source_kind in [  # 遍历数据集合，逐项执行同一套处理逻辑。
            *[(str(tag or "").strip(), "reason_sector") for tag in list(stock.get("reason_sector_labels") or [])],
            *[(str(tag or "").strip(), "reason_signal") for tag in list(stock.get("reason_signals") or [])],
        ]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
            candidate_name = _clean_text(tag) # 设置 candidate_name，保存后续处理需要使用的值。
            if not candidate_name or candidate_name in seen_local:  # 判断 not candidate_name or candidate_name in seen_local，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            seen_local.add(candidate_name) # 调用这行代码对应的处理能力，推进当前业务流程。
            direct_hits = _keyword_hit_count(candidate_name, keywords) # 设置 direct_hits，保存后续处理需要使用的值。
            if direct_hits <= 0:  # 判断 direct_hits <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            reason_backed = True # 设置 reason_backed，保存后续处理需要使用的值。
            score = direct_hits * 135 + match_score * 0.82 # 设置 score，保存后续处理需要使用的值。
            if source_kind == "reason_sector":  # 判断 source_kind == "reason_sector"，决定是否进入这个处理分支。
                score += 96 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            else:  # 处理上一个条件不成立时的备用逻辑。
                score += 84 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if candidate_name in sector_map:  # 判断 candidate_name in sector_map，决定是否进入这个处理分支。
                score += 72 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if not _is_generic_sector_label(candidate_name):  # 判断 not _is_generic_sector_label(candidate_name)，决定是否进入这个处理分支。
                score += 28 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            mapped_source = source_kind if candidate_name not in sector_map else f"{source_kind}+sector" # 设置 mapped_source，保存后续处理需要使用的值。
            _merge_sector_candidate(candidate_map, candidate_name, score, mapped_source, stock_code) # 调用这行代码对应的处理能力，推进当前业务流程。

        fallback_items: list[tuple[str, str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        primary_sector = _clean_text(stock.get("primary_sector")) # 设置 primary_sector，保存后续处理需要使用的值。
        if primary_sector:  # 判断 primary_sector，决定是否进入这个处理分支。
            fallback_items.append((primary_sector, "primary")) # 调用这行代码对应的处理能力，推进当前业务流程。
        fallback_items.extend((_clean_text(tag), "tag") for tag in list(stock.get("tags") or [])) # 调用这行代码对应的处理能力，推进当前业务流程。

        for tag, source_kind in fallback_items:  # 遍历数据集合，逐项执行同一套处理逻辑。
            candidate_name = _clean_text(tag) # 设置 candidate_name，保存后续处理需要使用的值。
            if not candidate_name or candidate_name in seen_local:  # 判断 not candidate_name or candidate_name in seen_local，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            seen_local.add(candidate_name) # 调用这行代码对应的处理能力，推进当前业务流程。
            direct_hits = _keyword_hit_count(candidate_name, keywords) # 设置 direct_hits，保存后续处理需要使用的值。
            if direct_hits <= 0:  # 判断 direct_hits <= 0，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if reason_backed and source_kind == "primary" and _is_generic_sector_label(candidate_name):  # 判断 reason_backed and source_kind == "primary" and _is_generic_sector_label(candidate_name)，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if reason_backed and source_kind == "tag" and _is_generic_sector_label(candidate_name) and candidate_name not in sector_map:  # 判断 reason_backed and source_kind == "tag" and _is_generic_sector_label(candidate_name) and candidate_name not in sector_map，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            score = direct_hits * 102 + match_score * 0.62 # 设置 score，保存后续处理需要使用的值。
            if source_kind == "primary":  # 判断 source_kind == "primary"，决定是否进入这个处理分支。
                score += 30 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            else:  # 处理上一个条件不成立时的备用逻辑。
                score += 16 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if candidate_name in sector_map:  # 判断 candidate_name in sector_map，决定是否进入这个处理分支。
                score += 56 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if not _is_generic_sector_label(candidate_name):  # 判断 not _is_generic_sector_label(candidate_name)，决定是否进入这个处理分支。
                score += 18 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            mapped_source = source_kind if candidate_name not in sector_map else f"{source_kind}+sector" # 设置 mapped_source，保存后续处理需要使用的值。
            _merge_sector_candidate(candidate_map, candidate_name, score, mapped_source, stock_code) # 调用这行代码对应的处理能力，推进当前业务流程。

    return _finalize_sector_candidates(candidate_map)[:8]  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_stock_candidate_pool(ranked_stocks: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _build_stock_candidate_pool 函数，把这段可复用处理逻辑集中封装。
    payload: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for stock in ranked_stocks[:8]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        payload.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "code": str(stock.get("code") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "name": str(stock.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "sector": str(stock.get("primary_sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "board": _safe_int(stock.get("board")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "amount": round(_safe_float(stock.get("amount")) / 1e8, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": _trim_text(stock.get("reason"), max_chars=90), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason_labels": list(stock.get("reason_labels") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason_sector_labels": list(stock.get("reason_sector_labels") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason_signals": list(stock.get("reason_signals") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                "tags": _unique_strings([str(tag or "") for tag in list(stock.get("tags") or [])])[:6], # 调用这行代码对应的处理能力，推进当前业务流程。
                "match_score": round(_safe_float(stock.get("match_score"), 0.0), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "primary_theme_key": str(stock.get("primary_theme_key") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "primary_theme_label": str(stock.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "parent_theme_key": str(stock.get("parent_theme_key") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme_status": str(stock.get("theme_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme_alignment_score": _safe_int(stock.get("theme_alignment_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "company_evidence_score": _safe_int(stock.get("company_evidence_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "timing_role": str(stock.get("timing_role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_status": str(stock.get("leader_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "core_eligible": bool(stock.get("core_eligible")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme_note": _trim_text(stock.get("theme_note"), max_chars=120), # 调用这行代码对应的处理能力，推进当前业务流程。
                "driver_evidence": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    _trim_text(item, max_chars=80) # 调用这行代码对应的处理能力，推进当前业务流程。
                    for item in list(stock.get("driver_evidence") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if _trim_text(item, max_chars=80)  # 判断 _trim_text(item, max_chars=80)，决定是否进入这个处理分支。
                ][:2], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_mapping_rule(label: str, base_rule: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:  # 定义 _resolve_mapping_rule 函数，把这段可复用处理逻辑集中封装。
    variants = SPLIT_FAMILY_RULES.get(str(base_rule.get("key") or "")) # 设置 variants，保存后续处理需要使用的值。
    if not variants:  # 判断 not variants，决定是否进入这个处理分支。
        return base_rule  # 返回当前函数的处理结果或页面要渲染的结构。

    ranked_variants: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for variant in variants:  # 遍历数据集合，逐项执行同一套处理逻辑。
        resolved = {**base_rule, **variant} # 设置 resolved，保存后续处理需要使用的值。
        label_hits = _keyword_hit_count(label, tuple(variant.get("us_keywords", ()))) # 设置 label_hits，保存后续处理需要使用的值。
        sector_rows = _match_a_share_sector_rows(resolved, ctx) # 设置 sector_rows，保存后续处理需要使用的值。
        focus_sectors = [item["sector_name"] for item in sector_rows[:4]] # 设置 focus_sectors，保存后续处理需要使用的值。
        stock_rows = _rank_matched_stocks(resolved, ctx, focus_sectors) # 设置 stock_rows，保存后续处理需要使用的值。
        if label_hits <= 0 and not sector_rows and not stock_rows:  # 判断 label_hits <= 0 and not sector_rows and not stock_rows，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        sector_score = sum(float(item["score"]) for item in sector_rows[:3]) # 设置 sector_score，保存后续处理需要使用的值。
        stock_score = sum(float(item["match_score"]) for item in stock_rows[:3]) * 8 # 设置 stock_score，保存后续处理需要使用的值。
        ranked_variants.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "rule": resolved, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "label_hits": label_hits, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "confidence": label_hits * 1000 + sector_score + stock_score, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    if not ranked_variants:  # 判断 not ranked_variants，决定是否进入这个处理分支。
        return base_rule  # 返回当前函数的处理结果或页面要渲染的结构。

    ranked_variants.sort(key=lambda item: (item["label_hits"], item["confidence"]), reverse=True) # 调用这行代码对应的处理能力，推进当前业务流程。
    best = ranked_variants[0] # 设置 best，保存后续处理需要使用的值。
    second = ranked_variants[1] if len(ranked_variants) > 1 else None # 设置 second，保存后续处理需要使用的值。

    if best["label_hits"] > 0:  # 判断 best["label_hits"] > 0，决定是否进入这个处理分支。
        if second is None:  # 判断 second is None，决定是否进入这个处理分支。
            return dict(best["rule"])  # 返回当前函数的处理结果或页面要渲染的结构。
        if best["label_hits"] > second["label_hits"] or best["confidence"] >= second["confidence"] * 1.08:  # 判断 best["label_hits"] > second["label_hits"] or best["confidence"] >= second["confidence"] * 1.08，决定是否进入这个处理分支。
            return dict(best["rule"])  # 返回当前函数的处理结果或页面要渲染的结构。
        return base_rule  # 返回当前函数的处理结果或页面要渲染的结构。

    if second is None and best["confidence"] > 350:  # 判断 second is None and best["confidence"] > 350，决定是否进入这个处理分支。
        return dict(best["rule"])  # 返回当前函数的处理结果或页面要渲染的结构。
    if second is not None and best["confidence"] >= max(second["confidence"] * 1.35, 420):  # 判断 second is not None and best["confidence"] >= max(second["confidence"] * 1.35, 420)，决定是否进入这个处理分支。
        return dict(best["rule"])  # 返回当前函数的处理结果或页面要渲染的结构。
    return base_rule  # 返回当前函数的处理结果或页面要渲染的结构。


def _focus_sector_match(stock: dict[str, Any], focus_set: set[str]) -> tuple[str, int]:  # 定义 _focus_sector_match 函数，把这段可复用处理逻辑集中封装。
    if not focus_set:  # 判断 not focus_set，决定是否进入这个处理分支。
        return "", 0  # 返回当前函数的处理结果或页面要渲染的结构。

    reason_sector_labels = [str(tag or "").strip() for tag in list(stock.get("reason_sector_labels") or [])] # 设置 reason_sector_labels，保存后续处理需要使用的值。
    primary_sector = str(stock.get("primary_sector") or "").strip() # 设置 primary_sector，保存后续处理需要使用的值。
    concept_tags = [str(tag or "").strip() for tag in list(stock.get("concepts") or [])] # 设置 concept_tags，保存后续处理需要使用的值。
    dragon_sector_tags = [str(tag or "").strip() for tag in list(stock.get("dragon_sectors") or [])] # 设置 dragon_sector_tags，保存后续处理需要使用的值。
    reason_signals = [str(tag or "").strip() for tag in list(stock.get("reason_signals") or [])] # 设置 reason_signals，保存后续处理需要使用的值。
    fallback_tags = [str(tag or "").strip() for tag in list(stock.get("tags") or [])] # 设置 fallback_tags，保存后续处理需要使用的值。

    for tag in reason_sector_labels:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if tag in focus_set:  # 判断 tag in focus_set，决定是否进入这个处理分支。
            return tag, 4  # 返回当前函数的处理结果或页面要渲染的结构。
    if primary_sector in focus_set:  # 判断 primary_sector in focus_set，决定是否进入这个处理分支。
        return primary_sector, 3  # 返回当前函数的处理结果或页面要渲染的结构。
    for tag in _unique_strings(concept_tags + dragon_sector_tags):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if tag in focus_set:  # 判断 tag in focus_set，决定是否进入这个处理分支。
            return tag, 2  # 返回当前函数的处理结果或页面要渲染的结构。
    for tag in reason_signals:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if tag in focus_set:  # 判断 tag in focus_set，决定是否进入这个处理分支。
            return tag, 1  # 返回当前函数的处理结果或页面要渲染的结构。
    for tag in fallback_tags:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if tag in focus_set:  # 判断 tag in focus_set，决定是否进入这个处理分支。
            return tag, 1  # 返回当前函数的处理结果或页面要渲染的结构。
    return "", 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _matched_focus_sector(stock: dict[str, Any], focus_set: set[str]) -> str:  # 定义 _matched_focus_sector 函数，把这段可复用处理逻辑集中封装。
    return _focus_sector_match(stock, focus_set)[0]  # 返回当前函数的处理结果或页面要渲染的结构。


def _mapping_theme_match_level(stock: dict[str, Any], rule: dict[str, Any]) -> int:  # 定义 _mapping_theme_match_level 函数，把这段可复用处理逻辑集中封装。
    rule_key = str(rule.get("key") or "").strip() # 设置 rule_key，保存后续处理需要使用的值。
    if not rule_key:  # 判断 not rule_key，决定是否进入这个处理分支。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。
    rule_parent = theme_parent_key(rule_key) # 设置 rule_parent，保存后续处理需要使用的值。
    primary_theme_key = str(stock.get("primary_theme_key") or "") # 设置 primary_theme_key，保存后续处理需要使用的值。
    parent_theme_key = str(stock.get("parent_theme_key") or "") # 设置 parent_theme_key，保存后续处理需要使用的值。
    secondary_theme_keys = [str(item or "").strip() for item in list(stock.get("secondary_theme_keys") or [])] # 设置 secondary_theme_keys，保存后续处理需要使用的值。
    if rule_parent:  # 判断 rule_parent，决定是否进入这个处理分支。
        if primary_theme_key == rule_key:  # 判断 primary_theme_key == rule_key，决定是否进入这个处理分支。
            return 3  # 返回当前函数的处理结果或页面要渲染的结构。
        if rule_key in secondary_theme_keys:  # 判断 rule_key in secondary_theme_keys，决定是否进入这个处理分支。
            return 1  # 返回当前函数的处理结果或页面要渲染的结构。
        return 0  # 返回当前函数的处理结果或页面要渲染的结构。
    if primary_theme_key and (  # 判断 primary_theme_key and (，决定是否进入这个处理分支。
        theme_key_matches_rule(primary_theme_key, rule_key) or theme_key_matches_rule(parent_theme_key, rule_key) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return 3  # 返回当前函数的处理结果或页面要渲染的结构。
    if any(theme_key_matches_rule(key, rule_key) for key in secondary_theme_keys):  # 判断 any(theme_key_matches_rule(key, rule_key) for key in secondary_theme_keys)，决定是否进入这个处理分支。
        return 1  # 返回当前函数的处理结果或页面要渲染的结构。
    return 0  # 返回当前函数的处理结果或页面要渲染的结构。


def _timing_role_bonus(role: str) -> int:  # 定义 _timing_role_bonus 函数，把这段可复用处理逻辑集中封装。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "leader": 20, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "core": 14, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "elastic": 8, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "late_follower": 3, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "isolated": -4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }.get(str(role or "").strip(), 0) # 调用这行代码对应的处理能力，推进当前业务流程。


def _leader_status_bonus(status: str) -> int:  # 定义 _leader_status_bonus 函数，把这段可复用处理逻辑集中封装。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "clear_leader": 12, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "contested_leader": 7, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "first_mover_only": 4, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }.get(str(status or "").strip(), 0) # 调用这行代码对应的处理能力，推进当前业务流程。


def _core_stock_eligible_for_rule(stock: dict[str, Any], rule: dict[str, Any]) -> bool:  # 定义 _core_stock_eligible_for_rule 函数，把这段可复用处理逻辑集中封装。
    if _mapping_theme_match_level(stock, rule) < 3:  # 判断 _mapping_theme_match_level(stock, rule) < 3，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if str(stock.get("theme_status") or "") != "known":  # 判断 str(stock.get("theme_status") or "") != "known"，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if str(stock.get("timing_role") or "") not in {"leader", "core", "elastic"}:  # 判断 str(stock.get("timing_role") or "") not in {"leader", "core", "elastic"}，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    if bool(stock.get("core_eligible")):  # 判断 bool(stock.get("core_eligible"))，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    return _safe_int(stock.get("theme_alignment_score")) >= 62 and _safe_int(stock.get("company_evidence_score")) >= 55  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_core_stocks_from_ranked(  # 定义 _pick_core_stocks_from_ranked 函数，把这段可复用处理逻辑集中封装。
    ranked: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    focus_sectors: list[str], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    rule: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not ranked:  # 判断 not ranked，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    focus_set = {str(name or "").strip() for name in focus_sectors if str(name or "").strip()} # 设置 focus_set，保存后续处理需要使用的值。
    strict_theme_pool = [item for item in ranked if _core_stock_eligible_for_rule(item, rule)] # 设置 strict_theme_pool，保存后续处理需要使用的值。
    theme_pool = [ # 设置 theme_pool，保存后续处理需要使用的值。
        item # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for item in ranked  # 遍历数据集合，逐项执行同一套处理逻辑。
        if _mapping_theme_match_level(item, rule) >= 3 and str(item.get("theme_status") or "") == "known"  # 判断 _mapping_theme_match_level(item, rule) >= 3 and str(item.get("theme_status") or "") == "known"，决定是否进入这个处理分支。
    ]
    active_pool = strict_theme_pool or theme_pool or ranked # 设置 active_pool，保存后续处理需要使用的值。
    focus_pool = [item for item in active_pool if _focus_sector_match(item, focus_set)[1] > 0] # 设置 focus_pool，保存后续处理需要使用的值。
    strict_focus_only = bool(focus_set and focus_pool) # 设置 strict_focus_only，保存后续处理需要使用的值。

    def focus_quality(stock: dict[str, Any]) -> int:  # 定义 focus_quality 函数，把这段可复用处理逻辑集中封装。
        return _focus_sector_match(stock, focus_set)[1]  # 返回当前函数的处理结果或页面要渲染的结构。

    def leader_score(stock: dict[str, Any]) -> float:  # 定义 leader_score 函数，把这段可复用处理逻辑集中封装。
        theme_alignment = _safe_int(stock.get("theme_alignment_score")) # 设置 theme_alignment，保存后续处理需要使用的值。
        company_evidence = _safe_int(stock.get("company_evidence_score")) # 设置 company_evidence，保存后续处理需要使用的值。
        return (  # 返回当前函数的处理结果或页面要渲染的结构。
            stock["match_score"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + focus_quality(stock) * 70 # 调用这行代码对应的处理能力，推进当前业务流程。
            + theme_alignment * 1.08 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + company_evidence * 0.34 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + _safe_int(stock.get("board")) * 22 # 调用这行代码对应的处理能力，推进当前业务流程。
            + min(_safe_float(stock.get("seal_money")) / 1e8, 24) # 调用这行代码对应的处理能力，推进当前业务流程。
            + _safe_int(stock.get("dragon_score")) * 0.4 # 调用这行代码对应的处理能力，推进当前业务流程。
            + _timing_role_bonus(str(stock.get("timing_role") or "")) * 2 # 调用这行代码对应的处理能力，推进当前业务流程。
            + _leader_status_bonus(str(stock.get("leader_status") or "")) # 调用这行代码对应的处理能力，推进当前业务流程。
        )

    def core_score(stock: dict[str, Any]) -> float:  # 定义 core_score 函数，把这段可复用处理逻辑集中封装。
        theme_alignment = _safe_int(stock.get("theme_alignment_score")) # 设置 theme_alignment，保存后续处理需要使用的值。
        company_evidence = _safe_int(stock.get("company_evidence_score")) # 设置 company_evidence，保存后续处理需要使用的值。
        return (  # 返回当前函数的处理结果或页面要渲染的结构。
            stock["match_score"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + focus_quality(stock) * 64 # 调用这行代码对应的处理能力，推进当前业务流程。
            + theme_alignment * 1.0 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + company_evidence * 0.28 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + min(_safe_float(stock.get("amount")) / 1e8, 30) # 调用这行代码对应的处理能力，推进当前业务流程。
            + min(_safe_float(stock.get("float_val")) / 1e8, 24) # 调用这行代码对应的处理能力，推进当前业务流程。
            + _safe_int(stock.get("dragon_score")) * 0.3 # 调用这行代码对应的处理能力，推进当前业务流程。
            + _timing_role_bonus(str(stock.get("timing_role") or "")) * 1.5 # 调用这行代码对应的处理能力，推进当前业务流程。
        )

    def elastic_score(stock: dict[str, Any]) -> float:  # 定义 elastic_score 函数，把这段可复用处理逻辑集中封装。
        theme_alignment = _safe_int(stock.get("theme_alignment_score")) # 设置 theme_alignment，保存后续处理需要使用的值。
        company_evidence = _safe_int(stock.get("company_evidence_score")) # 设置 company_evidence，保存后续处理需要使用的值。
        return (  # 返回当前函数的处理结果或页面要渲染的结构。
            stock["match_score"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + focus_quality(stock) * 58 # 调用这行代码对应的处理能力，推进当前业务流程。
            + theme_alignment * 0.92 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + company_evidence * 0.2 # 执行当前语句，完成该位置对应的数据处理或流程控制。
            + _safe_int(stock.get("board")) * 16 # 调用这行代码对应的处理能力，推进当前业务流程。
            + min(_safe_float(stock.get("turnover")), 24) # 调用这行代码对应的处理能力，推进当前业务流程。
            + min(_safe_float(stock.get("seal_money")) / 1e8, 18) # 调用这行代码对应的处理能力，推进当前业务流程。
            - min(_safe_float(stock.get("float_val")) / 1e8, 18) * 0.35 # 调用这行代码对应的处理能力，推进当前业务流程。
            + _timing_role_bonus(str(stock.get("timing_role") or "")) # 调用这行代码对应的处理能力，推进当前业务流程。
        )

    pools = [ # 设置 pools，保存后续处理需要使用的值。
        ("龙头", sorted(active_pool, key=leader_score, reverse=True)), # 调用这行代码对应的处理能力，推进当前业务流程。
        ("中军", sorted(active_pool, key=core_score, reverse=True)), # 调用这行代码对应的处理能力，推进当前业务流程。
        ("弹性", sorted(active_pool, key=elastic_score, reverse=True)), # 调用这行代码对应的处理能力，推进当前业务流程。
    ]
    picked: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    used_codes: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for role, pool in pools:  # 遍历数据集合，逐项执行同一套处理逻辑。
        chosen = None # 设置 chosen，保存后续处理需要使用的值。
        if strict_focus_only:  # 判断 strict_focus_only，决定是否进入这个处理分支。
            chosen = next( # 设置 chosen，保存后续处理需要使用的值。
                (
                    item # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    for item in pool  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if str(item.get("code") or "") not in used_codes  # 判断 str(item.get("code") or "") not in used_codes，决定是否进入这个处理分支。
                    and _focus_sector_match(item, focus_set)[1] > 0 # 调用这行代码对应的处理能力，推进当前业务流程。
                ),
                None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            )
        if chosen is None and not strict_focus_only:  # 判断 chosen is None and not strict_focus_only，决定是否进入这个处理分支。
            chosen = next((item for item in pool if str(item.get("code") or "") not in used_codes), None) # 设置 chosen，保存后续处理需要使用的值。
        if chosen is None:  # 判断 chosen is None，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        used_codes.add(str(chosen.get("code") or "")) # 调用这行代码对应的处理能力，推进当前业务流程。
        matched_sector = _matched_focus_sector(chosen, focus_set) # 设置 matched_sector，保存后续处理需要使用的值。
        picked.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "code": str(chosen.get("code") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "name": str(chosen.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "role": role, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sector": matched_sector or str(chosen.get("primary_sector") or (focus_sectors[0] if focus_sectors else "")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "board": _safe_int(chosen.get("board")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "amount": round(_safe_float(chosen.get("amount")) / 1e8, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                "reason": _trim_text(chosen.get("reason"), max_chars=80), # 调用这行代码对应的处理能力，推进当前业务流程。
                "primary_theme_label": str(chosen.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme_alignment_score": _safe_int(chosen.get("theme_alignment_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "timing_role": str(chosen.get("timing_role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "leader_status": str(chosen.get("leader_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "core_eligible": bool(chosen.get("core_eligible")), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme_note": _trim_text(chosen.get("theme_note"), max_chars=120), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
    return picked  # 返回当前函数的处理结果或页面要渲染的结构。


def _pick_core_stocks(rule: dict[str, Any], ctx: dict[str, Any], focus_sectors: list[str]) -> list[dict[str, Any]]:  # 定义 _pick_core_stocks 函数，把这段可复用处理逻辑集中封装。
    ranked = _rank_matched_stocks(rule, ctx, focus_sectors) # 设置 ranked，保存后续处理需要使用的值。
    return _pick_core_stocks_from_ranked(ranked, focus_sectors, rule)  # 返回当前函数的处理结果或页面要渲染的结构。


def _default_watch_points(mapping: dict[str, Any]) -> list[str]:  # 定义 _default_watch_points 函数，把这段可复用处理逻辑集中封装。
    sector_hint = str(mapping.get("a_share_sector_hint") or "对应方向") # 设置 sector_hint，保存后续处理需要使用的值。
    core_stocks = list(mapping.get("core_stocks") or []) # 设置 core_stocks，保存后续处理需要使用的值。
    leader = core_stocks[0]["name"] if core_stocks else "龙头股" # 设置 leader，保存后续处理需要使用的值。
    if mapping.get("direction") == "positive":  # 判断 mapping.get("direction") == "positive"，决定是否进入这个处理分支。
        return [  # 返回当前函数的处理结果或页面要渲染的结构。
            f"先看 {sector_hint} 竞价是否高开放量。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            f"再看 {leader} 是否高开后保持承接。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "观察板块是否从龙头扩散到中军和弹性股。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ]
    return [  # 返回当前函数的处理结果或页面要渲染的结构。
        f"先看 {sector_hint} 是否低开走弱或冲高回落。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"观察 {leader} 是否出现承接不足与炸板回落。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "若相关方向缺少扩散，说明外围负反馈仍在传导。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]


def _default_risks(mapping: dict[str, Any]) -> list[str]:  # 定义 _default_risks 函数，把这段可复用处理逻辑集中封装。
    if mapping.get("direction") == "positive":  # 判断 mapping.get("direction") == "positive"，决定是否进入这个处理分支。
        return ["若只拉单一权重而没有板块扩散，映射强度会打折。", "若高开后量能不足，容易冲高回落。"]  # 返回当前函数的处理结果或页面要渲染的结构。
    return ["A股若走独立主线，外围负反馈可能被削弱。", "若低开后快速修复，负向映射持续性会下降。"]  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_mapping_candidates(  # 定义 _build_mapping_candidates 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ctx: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    candidates: dict[tuple[str, str], dict[str, Any]] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for direction in ("positive", "negative"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        for row in _mapping_us_rows(payload, direction=direction):  # 遍历数据集合，逐项执行同一套处理逻辑。
            label = str(row.get("label") or "").strip() # 设置 label，保存后续处理需要使用的值。
            if not label:  # 判断 not label，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            matched_rule = next((rule for rule in MAPPING_RULES if _label_matches_rule(label, rule)), None) # 设置 matched_rule，保存后续处理需要使用的值。
            if matched_rule is None:  # 判断 matched_rule is None，决定是否进入这个处理分支。
                continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
            resolved_rule = _resolve_mapping_rule(label, matched_rule, ctx) # 设置 resolved_rule，保存后续处理需要使用的值。
            candidate_key = (direction, str(resolved_rule["key"])) # 设置 candidate_key，保存后续处理需要使用的值。
            candidate = candidates.get(candidate_key) # 设置 candidate，保存后续处理需要使用的值。
            if candidate is None:  # 判断 candidate is None，决定是否进入这个处理分支。
                matched_sector_rows = _match_a_share_sector_rows(resolved_rule, ctx) # 设置 matched_sector_rows，保存后续处理需要使用的值。
                seed_focus_sectors = [item["sector_name"] for item in matched_sector_rows[:4]] # 设置 seed_focus_sectors，保存后续处理需要使用的值。
                ranked_stocks = _rank_matched_stocks(resolved_rule, ctx, seed_focus_sectors) # 设置 ranked_stocks，保存后续处理需要使用的值。
                candidate_sectors = _build_sector_candidate_pool(resolved_rule, ctx, matched_sector_rows, ranked_stocks) # 设置 candidate_sectors，保存后续处理需要使用的值。
                focus_sectors = seed_focus_sectors[:3] # 设置 focus_sectors，保存后续处理需要使用的值。
                if not focus_sectors:  # 判断 not focus_sectors，决定是否进入这个处理分支。
                    focus_sectors = [str(item.get("name") or "").strip() for item in candidate_sectors[:3] if str(item.get("name") or "").strip()] # 设置 focus_sectors，保存后续处理需要使用的值。
                ranked_stocks = _rank_matched_stocks(resolved_rule, ctx, focus_sectors or seed_focus_sectors) # 设置 ranked_stocks，保存后续处理需要使用的值。
                core_stocks = _pick_core_stocks_from_ranked( # 设置 core_stocks，保存后续处理需要使用的值。
                    ranked_stocks, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    focus_sectors or seed_focus_sectors, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    resolved_rule, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
                candidate = { # 设置 candidate，保存后续处理需要使用的值。
                    "mapping_id": f"{direction}-{resolved_rule['key']}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "mapping_rule_key": str(resolved_rule["key"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "parent_rule_key": str(matched_rule["key"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "direction": direction, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "theme": str(resolved_rule["theme"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "a_share_sector_hint": str(resolved_rule["sector_hint"]), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "a_share_sectors": focus_sectors[:3], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "core_stocks": core_stocks, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "candidate_sectors": candidate_sectors, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "candidate_stocks": _build_stock_candidate_pool(ranked_stocks), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "us_labels": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_driver": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "summary": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "watch_points": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "risks": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "strength": "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "score": 0.0, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "focus_trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
                candidates[candidate_key] = candidate # 执行当前语句，完成该位置对应的数据处理或流程控制。
            candidate["us_labels"].append( # 调用这行代码对应的处理能力，推进当前业务流程。
                {
                    "kind": str(row.get("kind") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                    "label": label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "change_pct": _safe_float(row.get("change_pct"), 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
                }
            )
            candidate["score"] += abs(_safe_float(row.get("change_pct"), 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。

    positive = [candidate for (direction, _), candidate in candidates.items() if direction == "positive"] # 调用这行代码对应的处理能力，推进当前业务流程。
    negative = [candidate for (direction, _), candidate in candidates.items() if direction == "negative"] # 调用这行代码对应的处理能力，推进当前业务流程。

    def finalize(items: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 finalize 函数，把这段可复用处理逻辑集中封装。
        specialized_parent_keys = { # 设置 specialized_parent_keys，保存后续处理需要使用的值。
            str(item.get("parent_rule_key") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
            for item in items  # 遍历数据集合，逐项执行同一套处理逻辑。
            if str(item.get("mapping_rule_key") or "") != str(item.get("parent_rule_key") or "")  # 判断 str(item.get("mapping_rule_key") or "") != str(item.get("parent_rule_key") or "")，决定是否进入这个处理分支。
        }
        filtered_items = [ # 设置 filtered_items，保存后续处理需要使用的值。
            item # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for item in items  # 遍历数据集合，逐项执行同一套处理逻辑。
            if not (  # 判断 not (，决定是否进入这个处理分支。
                str(item.get("mapping_rule_key") or "") == str(item.get("parent_rule_key") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
                and str(item.get("parent_rule_key") or "") in specialized_parent_keys # 调用这行代码对应的处理能力，推进当前业务流程。
            )
        ]
        finalized: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for item in sorted(filtered_items, key=lambda current: current.get("score", 0.0), reverse=True)[:4]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            labels = item.get("us_labels", []) # 设置 labels，保存后续处理需要使用的值。
            label_text = "、".join( # 设置 label_text，保存后续处理需要使用的值。
                f"{entry['label']} {entry['change_pct']:+.2f}%" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                for entry in labels[:3]  # 遍历数据集合，逐项执行同一套处理逻辑。
                if entry.get("label")  # 判断 entry.get("label")，决定是否进入这个处理分支。
            )
            item["us_driver"] = label_text or "隔夜相关方向出现显著异动。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            item["strength"] = _direction_strength(_safe_float(item.get("score"), 0.0)) # 调用这行代码对应的处理能力，推进当前业务流程。
            sector_text = "、".join(item.get("a_share_sectors", [])[:3]) or item.get("a_share_sector_hint", "") # 设置 sector_text，保存后续处理需要使用的值。
            stock_text = "、".join( # 设置 stock_text，保存后续处理需要使用的值。
                f"{stock['role']} {stock['name']}({stock['code']})" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                for stock in item.get("core_stocks", [])[:3]  # 遍历数据集合，逐项执行同一套处理逻辑。
            )
            if item.get("direction") == "positive":  # 判断 item.get("direction") == "positive"，决定是否进入这个处理分支。
                item["summary"] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"隔夜 {label_text or '相关方向'} 偏强，A股优先关注 {sector_text} 的竞价强度。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    + (f" 核心观察 {stock_text}。" if stock_text else "") # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
            else:  # 处理上一个条件不成立时的备用逻辑。
                item["summary"] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"隔夜 {label_text or '相关方向'} 偏弱，A股需警惕 {sector_text} 的开盘承接。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    + (f" 重点观察 {stock_text} 的强弱反馈。" if stock_text else "") # 执行当前语句，完成该位置对应的数据处理或流程控制。
                )
            item["watch_points"] = _default_watch_points(item) # 调用这行代码对应的处理能力，推进当前业务流程。
            item["risks"] = _default_risks(item) # 调用这行代码对应的处理能力，推进当前业务流程。
            finalized.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
        return finalized  # 返回当前函数的处理结果或页面要渲染的结构。

    return finalize(positive), finalize(negative)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_evidence_queries(  # 定义 _build_evidence_queries 函数，把这段可复用处理逻辑集中封装。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    negative_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, str]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    queries: list[dict[str, str]] = [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
        {
            "bucket": "macro", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "query": f"{us_trade_date} US stock market close drivers treasury yields dollar oil VIX sector performance after close", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "bucket": "china_asset", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "query": f"{us_trade_date} China ADR US market close Alibaba PDD JD Baidu NetEase what moved", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "bucket": "macro", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "query": f"{us_trade_date} US stock market close biggest gainers losers sectors industries catalysts Reuters Bloomberg CNBC", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
        {
            "bucket": "macro", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "query": f"{us_trade_date} US treasury yields dollar crude gold copper bitcoin overnight market drivers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        },
    ]

    for row in (_rows(payload.get("us_sector_winners"))[:4] + _rows(payload.get("us_sector_losers"))[:4]):  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = str(row.get("sector") or "").strip() # 设置 label，保存后续处理需要使用的值。
        if label:  # 判断 label，决定是否进入这个处理分支。
            queries.append({"bucket": "sector", "query": f"{us_trade_date} US stock market sector {label} why moved"}) # 调用这行代码对应的处理能力，推进当前业务流程。

    for row in (_rows(payload.get("us_industry_winners"))[:4] + _rows(payload.get("us_industry_losers"))[:4]):  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = str(row.get("industry") or "").strip() # 设置 label，保存后续处理需要使用的值。
        if label:  # 判断 label，决定是否进入这个处理分支。
            queries.append({"bucket": "industry", "query": f"{us_trade_date} US stock industry {label} why moved"}) # 调用这行代码对应的处理能力，推进当前业务流程。

    for mapping in (positive_mappings[:4] + negative_mappings[:4]):  # 遍历数据集合，逐项执行同一套处理逻辑。
        labels = [str(entry.get("label") or "").strip() for entry in mapping.get("us_labels", [])[:2]] # 设置 labels，保存后续处理需要使用的值。
        if labels:  # 判断 labels，决定是否进入这个处理分支。
            queries.append({"bucket": "stock", "query": f"{us_trade_date} {' '.join(labels)} US stocks why moved"}) # 调用这行代码对应的处理能力，推进当前业务流程。

    deduped: list[dict[str, str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in queries:  # 遍历数据集合，逐项执行同一套处理逻辑。
        query = str(item.get("query") or "").strip() # 设置 query，保存后续处理需要使用的值。
        if not query:  # 判断 not query，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        key = query.lower() # 设置 key，保存后续处理需要使用的值。
        if key in seen:  # 判断 key in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(key) # 调用这行代码对应的处理能力，推进当前业务流程。
        deduped.append({"bucket": str(item.get("bucket") or "news"), "query": query}) # 调用这行代码对应的处理能力，推进当前业务流程。
    return deduped  # 返回当前函数的处理结果或页面要渲染的结构。


def _dedupe_evidence(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _dedupe_evidence 函数，把这段可复用处理逻辑集中封装。
    merged: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen_urls: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for row in sorted(rows, key=lambda item: _safe_float(item.get("score"), 0.0), reverse=True):  # 遍历数据集合，逐项执行同一套处理逻辑。
        url = str(row.get("url") or "").strip() # 设置 url，保存后续处理需要使用的值。
        if not url or url in seen_urls:  # 判断 not url or url in seen_urls，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen_urls.add(url) # 调用这行代码对应的处理能力，推进当前业务流程。
        merged.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "query": str(row.get("query") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "title": str(row.get("title") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "url": url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source": str(row.get("source") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "published_at": str(row.get("published_at") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "snippet": _trim_text(row.get("snippet"), max_chars=280), # 调用这行代码对应的处理能力，推进当前业务流程。
                "content": _trim_text(row.get("content") or row.get("raw_content"), max_chars=1200), # 调用这行代码对应的处理能力，推进当前业务流程。
                "score": _safe_float(row.get("score"), 0.0), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
        if len(merged) >= EXTERNAL_EVIDENCE_MAX_ITEMS:  # 判断 len(merged) >= EXTERNAL_EVIDENCE_MAX_ITEMS，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return merged  # 返回当前函数的处理结果或页面要渲染的结构。


async def _collect_report_evidence(  # 定义 _collect_report_evidence 函数，把这段可复用处理逻辑集中封装。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    negative_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not HAS_TAVILY_API_KEY:  # 判断 not HAS_TAVILY_API_KEY，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    queries = _build_evidence_queries(us_trade_date, payload, positive_mappings, negative_mappings) # 设置 queries，保存后续处理需要使用的值。
    tasks = [ # 设置 tasks，保存后续处理需要使用的值。
        asyncio.to_thread(_search_tavily_news, item["query"], bucket=item["bucket"], report_date=us_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        for item in queries  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True) # 设置 results，保存后续处理需要使用的值。

    collected: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item, result in zip(queries, results):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if isinstance(result, Exception):  # 判断 isinstance(result, Exception)，决定是否进入这个处理分支。
            logger.warning("external report tavily failed query=%s error=%s", item["query"], result)  # 记录运行日志，用于观察流程状态和排查问题。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for row in result:  # 遍历数据集合，逐项执行同一套处理逻辑。
            parsed = dict(row or {}) # 设置 parsed，保存后续处理需要使用的值。
            parsed["query"] = item["query"] # 执行当前语句，完成该位置对应的数据处理或流程控制。
            collected.append(parsed) # 调用这行代码对应的处理能力，推进当前业务流程。
    return _dedupe_evidence(collected)  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_llm_evidence_payload(evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _build_llm_evidence_payload 函数，把这段可复用处理逻辑集中封装。
    built: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    total_chars = 0 # 设置 total_chars，保存后续处理需要使用的值。
    for idx, item in enumerate(evidence, start=1):  # 遍历数据集合，逐项执行同一套处理逻辑。
        primary_text = str(item.get("content") or item.get("snippet") or "").strip() # 设置 primary_text，保存后续处理需要使用的值。
        if not primary_text:  # 判断 not primary_text，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        remaining = EXTERNAL_EVIDENCE_TOTAL_CHARS - total_chars # 设置 remaining，保存后续处理需要使用的值。
        if remaining <= 0:  # 判断 remaining <= 0，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        limited = primary_text[: min(EXTERNAL_EVIDENCE_PER_SOURCE_CHARS, remaining)] # 设置 limited，保存后续处理需要使用的值。
        total_chars += len(limited) # 调用这行代码对应的处理能力，推进当前业务流程。
        built.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "id": idx, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "title": str(item.get("title") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "source": str(item.get("source") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "published_at": str(item.get("published_at") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "url": str(item.get("url") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "query": str(item.get("query") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "snippet": str(item.get("snippet") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "full_text": limited, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )
    return built  # 返回当前函数的处理结果或页面要渲染的结构。


def _best_reason_for_label(evidence: list[dict[str, Any]], *labels: str) -> str:  # 定义 _best_reason_for_label 函数，把这段可复用处理逻辑集中封装。
    normalized_labels = [str(label or "").strip().lower() for label in labels if str(label or "").strip()] # 设置 normalized_labels，保存后续处理需要使用的值。
    if not normalized_labels:  # 判断 not normalized_labels，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。

    scored: list[tuple[float, str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in evidence:  # 遍历数据集合，逐项执行同一套处理逻辑。
        haystack = " ".join( # 设置 haystack，保存后续处理需要使用的值。
            [
                str(item.get("query") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(item.get("title") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(item.get("snippet") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(item.get("content") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            ]
        ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
        if not haystack:  # 判断 not haystack，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        hits = sum(1 for label in normalized_labels if label in haystack) # 设置 hits，保存后续处理需要使用的值。
        if hits <= 0:  # 判断 hits <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        title = str(item.get("title") or "").strip() # 设置 title，保存后续处理需要使用的值。
        snippet = _trim_text(item.get("snippet") or item.get("content"), max_chars=180) # 设置 snippet，保存后续处理需要使用的值。
        if title and snippet:  # 判断 title and snippet，决定是否进入这个处理分支。
            summary = f"{title}: {snippet}" # 设置 summary，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            summary = title or snippet # 设置 summary，保存后续处理需要使用的值。
        if not summary:  # 判断 not summary，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        score = _safe_float(item.get("score"), 0.0) + hits # 设置 score，保存后续处理需要使用的值。
        scored.append((score, summary)) # 调用这行代码对应的处理能力，推进当前业务流程。

    if not scored:  # 判断 not scored，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    scored.sort(key=lambda row: row[0], reverse=True) # 调用这行代码对应的处理能力，推进当前业务流程。
    return scored[0][1]  # 返回当前函数的处理结果或页面要渲染的结构。


def _reason_candidates_for_label(  # 定义 _reason_candidates_for_label 函数，把这段可复用处理逻辑集中封装。
    evidence: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *labels: str,
    max_items: int = 2, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    normalized_labels = [str(label or "").strip().lower() for label in labels if str(label or "").strip()] # 设置 normalized_labels，保存后续处理需要使用的值。
    if not normalized_labels:  # 判断 not normalized_labels，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。

    scored: list[tuple[float, str]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in evidence:  # 遍历数据集合，逐项执行同一套处理逻辑。
        haystack = " ".join( # 设置 haystack，保存后续处理需要使用的值。
            [
                str(item.get("query") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(item.get("title") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(item.get("snippet") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                str(item.get("content") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            ]
        ).lower() # 调用这行代码对应的处理能力，推进当前业务流程。
        if not haystack:  # 判断 not haystack，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        hits = sum(1 for label in normalized_labels if label in haystack) # 设置 hits，保存后续处理需要使用的值。
        if hits <= 0:  # 判断 hits <= 0，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        title = str(item.get("title") or "").strip() # 设置 title，保存后续处理需要使用的值。
        snippet = _trim_text(item.get("snippet") or item.get("content"), max_chars=220) # 设置 snippet，保存后续处理需要使用的值。
        summary = f"{title}: {snippet}" if title and snippet else title or snippet # 设置 summary，保存后续处理需要使用的值。
        if not summary:  # 判断 not summary，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        scored.append((_safe_float(item.get("score"), 0.0) + hits, summary)) # 调用这行代码对应的处理能力，推进当前业务流程。

    if not scored:  # 判断 not scored，决定是否进入这个处理分支。
        return []  # 返回当前函数的处理结果或页面要渲染的结构。
    scored.sort(key=lambda row: row[0], reverse=True) # 调用这行代码对应的处理能力，推进当前业务流程。
    results: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for _, summary in scored:  # 遍历数据集合，逐项执行同一套处理逻辑。
        key = summary.lower() # 设置 key，保存后续处理需要使用的值。
        if key in seen:  # 判断 key in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(key) # 调用这行代码对应的处理能力，推进当前业务流程。
        results.append(summary) # 调用这行代码对应的处理能力，推进当前业务流程。
        if len(results) >= max_items:  # 判断 len(results) >= max_items，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return results  # 返回当前函数的处理结果或页面要渲染的结构。


def _contains_chinese(text: str) -> bool:  # 定义 _contains_chinese 函数，把这段可复用处理逻辑集中封装。
    return any("\u4e00" <= ch <= "\u9fff" for ch in str(text or ""))  # 返回当前函数的处理结果或页面要渲染的结构。


def _trim_reason_display(value: Any, *, max_chars: int = 56) -> str:  # 定义 _trim_reason_display 函数，把这段可复用处理逻辑集中封装。
    text = _clean_text(value) # 设置 text，保存后续处理需要使用的值。
    if len(text) <= max_chars:  # 判断 len(text) <= max_chars，决定是否进入这个处理分支。
        return text  # 返回当前函数的处理结果或页面要渲染的结构。
    return f"{text[: max_chars - 3].rstrip()}..."  # 返回当前函数的处理结果或页面要渲染的结构。


def _attach_market_reasons(payload: dict[str, Any], evidence: list[dict[str, Any]]) -> None:  # 定义 _attach_market_reasons 函数，把这段可复用处理逻辑集中封装。
    for row in _rows(payload.get("us_sector_winners")) + _rows(payload.get("us_sector_losers")):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if str(row.get("reason") or "").strip():  # 判断 str(row.get("reason") or "").strip()，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        row["reason"] = _best_reason_for_label(evidence, str(row.get("sector") or "")) # 调用这行代码对应的处理能力，推进当前业务流程。

    for row in _rows(payload.get("us_industry_winners")) + _rows(payload.get("us_industry_losers")):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if str(row.get("reason") or "").strip():  # 判断 str(row.get("reason") or "").strip()，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        row["reason"] = _best_reason_for_label( # 调用这行代码对应的处理能力，推进当前业务流程。
            evidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            str(row.get("industry") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            str(row.get("sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        )


def _collect_market_reason_items(payload: dict[str, Any], evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _collect_market_reason_items 函数，把这段可复用处理逻辑集中封装。
    items: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。

    def append_item(kind: str, label: str, sector: str = "") -> None:  # 定义 append_item 函数，把这段可复用处理逻辑集中封装。
        normalized_label = str(label or "").strip() # 设置 normalized_label，保存后续处理需要使用的值。
        if not normalized_label:  # 判断 not normalized_label，决定是否进入这个处理分支。
            return # 返回计算或组装后的结果，交给调用方继续使用。
        item_id = f"{kind}::{normalized_label}" # 设置 item_id，保存后续处理需要使用的值。
        if item_id in seen:  # 判断 item_id in seen，决定是否进入这个处理分支。
            return # 返回计算或组装后的结果，交给调用方继续使用。
        seen.add(item_id) # 调用这行代码对应的处理能力，推进当前业务流程。
        candidates = _reason_candidates_for_label( # 设置 candidates，保存后续处理需要使用的值。
            evidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            normalized_label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            sector, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            max_items=2, # 设置 max_items，保存后续处理需要使用的值。
        )
        if not candidates:  # 判断 not candidates，决定是否进入这个处理分支。
            return # 返回计算或组装后的结果，交给调用方继续使用。
        items.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "id": item_id, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "kind": kind, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "label": normalized_label, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "sector": str(sector or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "evidence_candidates": candidates, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            }
        )

    for row in _rows(payload.get("us_sector_winners")) + _rows(payload.get("us_sector_losers")):  # 遍历数据集合，逐项执行同一套处理逻辑。
        append_item("sector", str(row.get("sector") or "")) # 调用这行代码对应的处理能力，推进当前业务流程。
    for row in _rows(payload.get("us_industry_winners")) + _rows(payload.get("us_industry_losers")):  # 遍历数据集合，逐项执行同一套处理逻辑。
        append_item("industry", str(row.get("industry") or ""), str(row.get("sector") or "")) # 调用这行代码对应的处理能力，推进当前业务流程。
    return items  # 返回当前函数的处理结果或页面要渲染的结构。


async def _generate_market_reason_summaries(  # 定义 _generate_market_reason_summaries 函数，把这段可复用处理逻辑集中封装。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    items = _collect_market_reason_items(payload, evidence) # 设置 items，保存后续处理需要使用的值。
    if not items:  # 判断 not items，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "You convert English market news evidence into concise Chinese catalyst blurbs for a dashboard. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "For each item, write one short Chinese sentence, usually 18 to 36 Chinese characters. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "It must explain the direct driver clearly, but stay brief. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Do not output source names, links, article titles, or investment advice. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Return strict JSON only." # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "items": items, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "items": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "id": "same as input id", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "reason": "short Chinese catalyst blurb, 18-36 Chinese chars", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ]
        },
    }
    request_payload = { # 设置 request_payload，保存后续处理需要使用的值。
        "model": EXTERNAL_CLOSE_REPORT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "temperature": 0.1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_tokens": 2200, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "response_format": {"type": "json_object"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "messages": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "system", "content": system_prompt}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}, # 调用这行代码对应的处理能力，推进当前业务流程。
        ],
    }

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        llm_payload = await asyncio.to_thread(_call_longcat_chat, request_payload, prefer_stream=False) # 设置 llm_payload，保存后续处理需要使用的值。
        content = _extract_longcat_content(llm_payload) # 设置 content，保存后续处理需要使用的值。
        parsed = _extract_json_payload(content) # 设置 parsed，保存后续处理需要使用的值。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("external market reason summarize failed: %s", exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    localized: dict[str, str] = {} # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in parsed.get("items", []) if isinstance(parsed.get("items"), list) else []:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if not isinstance(row, dict):  # 判断 not isinstance(row, dict)，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        item_id = str(row.get("id") or "").strip() # 设置 item_id，保存后续处理需要使用的值。
        reason = _trim_reason_display(row.get("reason"), max_chars=56) # 设置 reason，保存后续处理需要使用的值。
        if item_id and reason and _contains_chinese(reason):  # 判断 item_id and reason and _contains_chinese(reason)，决定是否进入这个处理分支。
            localized[item_id] = reason # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return localized  # 返回当前函数的处理结果或页面要渲染的结构。


def _apply_market_reason_summaries(payload: dict[str, Any], localized: dict[str, str]) -> None:  # 定义 _apply_market_reason_summaries 函数，把这段可复用处理逻辑集中封装。
    if not localized:  # 判断 not localized，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    for row in _rows(payload.get("us_sector_winners")) + _rows(payload.get("us_sector_losers")):  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = str(row.get("sector") or "").strip() # 设置 label，保存后续处理需要使用的值。
        localized_reason = localized.get(f"sector::{label}") # 设置 localized_reason，保存后续处理需要使用的值。
        if localized_reason:  # 判断 localized_reason，决定是否进入这个处理分支。
            row["reason"] = localized_reason # 执行当前语句，完成该位置对应的数据处理或流程控制。

    for row in _rows(payload.get("us_industry_winners")) + _rows(payload.get("us_industry_losers")):  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = str(row.get("industry") or "").strip() # 设置 label，保存后续处理需要使用的值。
        localized_reason = localized.get(f"industry::{label}") # 设置 localized_reason，保存后续处理需要使用的值。
        if localized_reason:  # 判断 localized_reason，决定是否进入这个处理分支。
            row["reason"] = localized_reason # 执行当前语句，完成该位置对应的数据处理或流程控制。


def _mapping_candidates_for_llm(items: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _mapping_candidates_for_llm 函数，把这段可复用处理逻辑集中封装。
    payload: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in items:  # 遍历数据集合，逐项执行同一套处理逻辑。
        payload.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "mapping_id": str(item.get("mapping_id") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "direction": str(item.get("direction") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "theme": str(item.get("theme") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "a_share_sector_hint": str(item.get("a_share_sector_hint") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "a_share_sectors": list(item.get("a_share_sectors") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                "us_labels": list(item.get("us_labels") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                "candidate_sectors": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    {
                        "name": str(sector.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "score": round(_safe_float(sector.get("score"), 0.0), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "source": str(sector.get("source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                    }
                    for sector in list(item.get("candidate_sectors") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if str(sector.get("name") or "").strip()  # 判断 str(sector.get("name") or "").strip()，决定是否进入这个处理分支。
                ],
                "core_stocks": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    {
                        "code": str(stock.get("code") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "name": str(stock.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "role": str(stock.get("role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "sector": str(stock.get("sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "board": _safe_int(stock.get("board")), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "reason": str(stock.get("reason") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "primary_theme_label": str(stock.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "theme_alignment_score": _safe_int(stock.get("theme_alignment_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "timing_role": str(stock.get("timing_role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "leader_status": str(stock.get("leader_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "theme_note": str(stock.get("theme_note") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                    }
                    for stock in list(item.get("core_stocks") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                ],
                "candidate_stocks": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    {
                        "code": str(stock.get("code") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "name": str(stock.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "sector": str(stock.get("sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "board": _safe_int(stock.get("board")), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "amount": round(_safe_float(stock.get("amount"), 0.0), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "reason": str(stock.get("reason") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "reason_signals": list(stock.get("reason_signals") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "reason_sector_labels": list(stock.get("reason_sector_labels") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "tags": list(stock.get("tags") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "primary_theme_key": str(stock.get("primary_theme_key") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "primary_theme_label": str(stock.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "parent_theme_key": str(stock.get("parent_theme_key") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "theme_status": str(stock.get("theme_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "theme_alignment_score": _safe_int(stock.get("theme_alignment_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "company_evidence_score": _safe_int(stock.get("company_evidence_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "timing_role": str(stock.get("timing_role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "leader_status": str(stock.get("leader_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "core_eligible": bool(stock.get("core_eligible")), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "theme_note": str(stock.get("theme_note") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                        "driver_evidence": list(stock.get("driver_evidence") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                    }
                    for stock in list(item.get("candidate_stocks") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if str(stock.get("code") or "").strip()  # 判断 str(stock.get("code") or "").strip()，决定是否进入这个处理分支。
                ],
                "local_summary": str(item.get("summary") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                "local_watch_points": list(item.get("watch_points") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
                "local_risks": list(item.get("risks") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


async def _refine_mapping_candidates_with_longcat(  # 定义 _refine_mapping_candidates_with_longcat 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    negative_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "You are an A-share mapping normalizer. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "For each mapping candidate, choose the tightest and most internally consistent A-share sectors and core stocks. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "You may only choose from the supplied candidate_sectors and candidate_stocks. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Do not invent new sectors, new stocks, or new stock codes. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Treat primary_theme_label, theme_alignment_score, timing_role, leader_status, and core_eligible as hard selection hints. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Prefer stocks whose primary theme matches the mapping logic; avoid stocks that only match by broad concept overlap. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Prefer narrower subchains over broad mixed groups when the candidates obviously belong to different industries. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Return strict JSON only." # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "a_share_trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_trade_date": us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "mapping_selection_rules": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "若候选板块明显属于不同产业链，不要混在一条映射里，优先选择更窄的子主题对应板块。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "若某候选股票所在行业与该映射主逻辑不一致，不要选入核心股。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "优先选择 primary_theme_label 与映射方向一致、theme_alignment_score 更高、timing_role 更接近 龙头/中军/弹性 的股票。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "若某股票 core_eligible=false 且存在更一致的候选，不要把它放入核心股。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "最多选择3个A股板块、3只核心股；若证据不足，可少选。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "core_stock_codes 只能从 candidate_stocks 中选择，顺序即 龙头/中军/弹性。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ],
        "positive_mapping_candidates": _mapping_candidates_for_llm(positive_mappings), # 调用这行代码对应的处理能力，推进当前业务流程。
        "negative_mapping_candidates": _mapping_candidates_for_llm(negative_mappings), # 调用这行代码对应的处理能力，推进当前业务流程。
        "evidence": _build_llm_evidence_payload(evidence)[:12], # 调用这行代码对应的处理能力，推进当前业务流程。
        "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "positive_mappings": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "mapping_id": "必须与输入候选一致", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "a_share_sectors": ["只能从 candidate_sectors.name 中选择"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "core_stock_codes": ["只能从 candidate_stocks.code 中选择，顺序为龙头/中军/弹性"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "selection_note": "一句中文，解释为何这样收窄", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
            "negative_mappings": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "mapping_id": "必须与输入候选一致", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "a_share_sectors": ["只能从 candidate_sectors.name 中选择"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "core_stock_codes": ["只能从 candidate_stocks.code 中选择，顺序为龙头/中军/弹性"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "selection_note": "一句中文，解释为何这样收窄", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
        },
    }
    request_payload = { # 设置 request_payload，保存后续处理需要使用的值。
        "model": EXTERNAL_CLOSE_REPORT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "temperature": 0.1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_tokens": 2200, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "response_format": {"type": "json_object"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "messages": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "system", "content": system_prompt}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}, # 调用这行代码对应的处理能力，推进当前业务流程。
        ],
    }
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        llm_payload = await asyncio.to_thread(_call_longcat_chat, request_payload, prefer_stream=False) # 设置 llm_payload，保存后续处理需要使用的值。
        content = _extract_longcat_content(llm_payload) # 设置 content，保存后续处理需要使用的值。
        return _extract_json_payload(content)  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("external mapping refinement longcat failed trade_date=%s error=%s", trade_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_close_report_prompt_payload(  # 定义 _build_close_report_prompt_payload 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    a_share_ctx: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector_snapshot: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    negative_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> tuple[str, dict[str, Any]]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "You are an overnight US-to-A-share strategist. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Produce a comprehensive Chinese close-to-open mapping report for the next A-share trading day. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Use only the supplied facts, evidence, mapping candidates, and candidate A-share core stocks. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Do not invent sectors, stocks, prices, catalysts, or A-share names/codes that are not provided. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "When mentioning A-share core stocks, choose only from the provided core_stocks. " # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "Return strict JSON only, without markdown code fences." # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "a_share_trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_trade_date": us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "a_share_reference_date": str(a_share_ctx.get("trade_date") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_snapshot": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "indices": _rows(payload.get("us_indices"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
            "rates": _rows(payload.get("rates"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
            "fx": _rows(payload.get("fx"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
            "sector_winners": _rows(payload.get("us_sector_winners"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
            "sector_losers": _rows(payload.get("us_sector_losers"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
            "industry_winners": _rows(payload.get("us_industry_winners"))[:10], # 调用这行代码对应的处理能力，推进当前业务流程。
            "industry_losers": _rows(payload.get("us_industry_losers"))[:10], # 调用这行代码对应的处理能力，推进当前业务流程。
        },
        "a_share_sector_snapshot": sector_snapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "positive_mapping_candidates": _mapping_candidates_for_llm(positive_mappings), # 调用这行代码对应的处理能力，推进当前业务流程。
        "negative_mapping_candidates": _mapping_candidates_for_llm(negative_mappings), # 调用这行代码对应的处理能力，推进当前业务流程。
        "evidence": _build_llm_evidence_payload(evidence), # 调用这行代码对应的处理能力，推进当前业务流程。
        "report_outline": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## 隔夜一句话结论", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## 昨夜美股大总结", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## 美股最强板块与催化", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## 美股最弱板块与压制", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## A股正向映射", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## A股负向映射", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## A股核心股观察", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## 明日盘前确认点", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## 风险提示", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ],
        "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "executive_summary": "2-4句中文，先给出隔夜结论和次日A股最值得看的方向", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "market_overview": "2-4句中文，解释指数/利率/美元/油价/波动率如何影响A股风格", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "positive_mappings": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "mapping_id": "必须与输入候选保持一致", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "summary": "对该方向的简洁判断，明确写出美股到A股的传导逻辑", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_driver": "隔夜驱动描述，写明板块/行业/核心美股证据", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "strength": "强/中/观察", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "watch_points": ["最多3条，必须可盘前验证"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "risks": ["最多3条，必须与该方向直接相关"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
            "pre_market_checks": ["最多5条，写成盘前最该看的确认点"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "risk_notes": ["最多4条，写成需要防范的外部风险"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "negative_mappings": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "mapping_id": "必须与输入候选保持一致", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "summary": "对该方向的简洁判断，明确写出压制链条", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_driver": "隔夜驱动描述，写明板块/行业/核心美股证据", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "strength": "强/中/观察", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "watch_points": ["最多3条，必须可盘前验证"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "risks": ["最多3条，必须与该方向直接相关"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
        },
    }
    return system_prompt, user_payload  # 返回当前函数的处理结果或页面要渲染的结构。


async def _generate_llm_close_report(  # 定义 _generate_llm_close_report 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    negative_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    a_share_ctx: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    evidence: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if not LONGCAT_API_KEY:  # 判断 not LONGCAT_API_KEY，决定是否进入这个处理分支。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。

    sector_snapshot = [ # 设置 sector_snapshot，保存后续处理需要使用的值。
        {
            "sector_name": str(row.sector_name or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
            "limit_up_count": _safe_int(row.limit_up_count), # 调用这行代码对应的处理能力，推进当前业务流程。
            "fried_count": _safe_int(row.fried_count), # 调用这行代码对应的处理能力，推进当前业务流程。
            "total_seal_money": round(_safe_float(row.total_seal_money) / 1e8, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
            "net_inflow": round(_safe_float(row.net_inflow) / 1e8, 2), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
        for row in list(a_share_ctx.get("sectors") or [])[:12]  # 遍历数据集合，逐项执行同一套处理逻辑。
    ]

    system_prompt = ( # 设置 system_prompt，保存后续处理需要使用的值。
        "你是A股盘前策略研究员。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "请基于输入的隔夜美股事实、网页证据、A股候选映射方向和候选核心股，" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "输出一份服务次日A股盘前与日后复盘的《收盘映射报告》。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "只能使用输入里的事实和候选，不得编造不存在的美股/A股股票、涨跌幅、板块或催化。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "若提到A股核心股，只能从提供的 core_stocks 中选择，代码和名称不能改。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "请输出 JSON，不要使用 markdown 代码块。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    user_payload = { # 设置 user_payload，保存后续处理需要使用的值。
        "a_share_trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_trade_date": us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "a_share_reference_date": str(a_share_ctx.get("trade_date") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_snapshot": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "indices": _rows(payload.get("us_indices"))[:6], # 调用这行代码对应的处理能力，推进当前业务流程。
            "rates": _rows(payload.get("rates"))[:6], # 调用这行代码对应的处理能力，推进当前业务流程。
            "fx": _rows(payload.get("fx"))[:6], # 调用这行代码对应的处理能力，推进当前业务流程。
            "sector_winners": _rows(payload.get("us_sector_winners"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
            "sector_losers": _rows(payload.get("us_sector_losers"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
            "industry_winners": _rows(payload.get("us_industry_winners"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
            "industry_losers": _rows(payload.get("us_industry_losers"))[:8], # 调用这行代码对应的处理能力，推进当前业务流程。
        },
        "a_share_sector_snapshot": sector_snapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "positive_mapping_candidates": _mapping_candidates_for_llm(positive_mappings), # 调用这行代码对应的处理能力，推进当前业务流程。
        "negative_mapping_candidates": _mapping_candidates_for_llm(negative_mappings), # 调用这行代码对应的处理能力，推进当前业务流程。
        "evidence": _build_llm_evidence_payload(evidence), # 调用这行代码对应的处理能力，推进当前业务流程。
        "output_schema": { # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "report_markdown": "完整 markdown 报告字符串", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "positive_mappings": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "mapping_id": "必须与输入候选一致", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "summary": "对该方向的简洁判断", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_driver": "隔夜驱动描述", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "strength": "强/中/观察", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "watch_points": ["最多3条"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "risks": ["最多3条"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
            "negative_mappings": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {
                    "mapping_id": "必须与输入候选一致", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "summary": "对该方向的简洁判断", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "us_driver": "隔夜驱动描述", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "strength": "强/中/观察", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "watch_points": ["最多3条"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "risks": ["最多3条"], # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ],
        },
    }
    system_prompt, user_payload = _build_close_report_prompt_payload( # 调用这行代码对应的处理能力，推进当前业务流程。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        a_share_ctx, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        sector_snapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        positive_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        negative_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        evidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    request_payload = { # 设置 request_payload，保存后续处理需要使用的值。
        "model": EXTERNAL_CLOSE_REPORT_MODEL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "temperature": 0.1, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "max_tokens": min(EXTERNAL_LONGCAT_MAX_TOKENS, EXTERNAL_CLOSE_REPORT_MAX_TOKENS), # 调用这行代码对应的处理能力，推进当前业务流程。
        "response_format": {"type": "json_object"}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "messages": [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "system", "content": system_prompt}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}, # 调用这行代码对应的处理能力，推进当前业务流程。
        ],
    }

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        llm_payload = await asyncio.to_thread(_call_longcat_chat, request_payload, prefer_stream=False) # 设置 llm_payload，保存后续处理需要使用的值。
        content = _extract_longcat_content(llm_payload) # 设置 content，保存后续处理需要使用的值。
        return _extract_json_payload(content)  # 返回当前函数的处理结果或页面要渲染的结构。
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning("external close report longcat failed trade_date=%s error=%s", trade_date, exc)  # 记录运行日志，用于观察流程状态和排查问题。
        return {}  # 返回当前函数的处理结果或页面要渲染的结构。


def _merge_mapping_updates(local_items: list[dict[str, Any]], llm_items: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _merge_mapping_updates 函数，把这段可复用处理逻辑集中封装。
    llm_map = { # 设置 llm_map，保存后续处理需要使用的值。
        str(item.get("mapping_id") or "").strip(): item # 调用这行代码对应的处理能力，推进当前业务流程。
        for item in llm_items  # 遍历数据集合，逐项执行同一套处理逻辑。
        if isinstance(item, dict) and str(item.get("mapping_id") or "").strip()  # 判断 isinstance(item, dict) and str(item.get("mapping_id") or "").strip()，决定是否进入这个处理分支。
    }
    role_labels = ("龙头", "中军", "弹性") # 设置 role_labels，保存后续处理需要使用的值。
    merged: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in local_items:  # 遍历数据集合，逐项执行同一套处理逻辑。
        current = dict(item) # 设置 current，保存后续处理需要使用的值。
        llm_item = llm_map.get(str(item.get("mapping_id") or "")) # 设置 llm_item，保存后续处理需要使用的值。
        if llm_item is not None:  # 判断 llm_item is not None，决定是否进入这个处理分支。
            direct_sector_names = { # 设置 direct_sector_names，保存后续处理需要使用的值。
                str(entry.get("name") or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
                for entry in list(current.get("candidate_sectors") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                if str(entry.get("source") or "").strip() == "daily_sector" and str(entry.get("name") or "").strip()  # 判断 str(entry.get("source") or "").strip() == "daily_sector" and str(entry.get("name") or "").strip()，决定是否进入这个处理分支。
            }
            current_sector_names = [str(value) for value in list(current.get("a_share_sectors") or []) if str(value).strip()] # 设置 current_sector_names，保存后续处理需要使用的值。
            allow_structural_override = not current_sector_names or not any(name in direct_sector_names for name in current_sector_names) # 设置 allow_structural_override，保存后续处理需要使用的值。
            summary = _trim_text(llm_item.get("summary"), max_chars=180) # 设置 summary，保存后续处理需要使用的值。
            us_driver = _trim_text(llm_item.get("us_driver"), max_chars=180) # 设置 us_driver，保存后续处理需要使用的值。
            watch_points = _unique_strings([str(value) for value in list(llm_item.get("watch_points") or [])])[:3] # 设置 watch_points，保存后续处理需要使用的值。
            risks = _unique_strings([str(value) for value in list(llm_item.get("risks") or [])])[:3] # 设置 risks，保存后续处理需要使用的值。
            strength = str(llm_item.get("strength") or "").strip() # 设置 strength，保存后续处理需要使用的值。
            if summary:  # 判断 summary，决定是否进入这个处理分支。
                current["summary"] = summary # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if us_driver:  # 判断 us_driver，决定是否进入这个处理分支。
                current["us_driver"] = us_driver # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if watch_points:  # 判断 watch_points，决定是否进入这个处理分支。
                current["watch_points"] = watch_points # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if risks:  # 判断 risks，决定是否进入这个处理分支。
                current["risks"] = risks # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if strength:  # 判断 strength，决定是否进入这个处理分支。
                current["strength"] = strength # 执行当前语句，完成该位置对应的数据处理或流程控制。
            selected_sectors = _unique_strings([str(value) for value in list(llm_item.get("a_share_sectors") or [])]) # 设置 selected_sectors，保存后续处理需要使用的值。
            if allow_structural_override and selected_sectors:  # 判断 allow_structural_override and selected_sectors，决定是否进入这个处理分支。
                allowed_sectors = { # 设置 allowed_sectors，保存后续处理需要使用的值。
                    str(entry.get("name") or "").strip(): str(entry.get("name") or "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
                    for entry in list(current.get("candidate_sectors") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if str(entry.get("name") or "").strip()  # 判断 str(entry.get("name") or "").strip()，决定是否进入这个处理分支。
                }
                filtered_sectors = [allowed_sectors[name] for name in selected_sectors if name in allowed_sectors][:3] # 设置 filtered_sectors，保存后续处理需要使用的值。
                if filtered_sectors:  # 判断 filtered_sectors，决定是否进入这个处理分支。
                    current["a_share_sectors"] = filtered_sectors # 执行当前语句，完成该位置对应的数据处理或流程控制。
            selected_codes = _unique_strings([str(value) for value in list(llm_item.get("core_stock_codes") or [])]) # 设置 selected_codes，保存后续处理需要使用的值。
            if allow_structural_override and selected_codes:  # 判断 allow_structural_override and selected_codes，决定是否进入这个处理分支。
                allowed_stocks = { # 设置 allowed_stocks，保存后续处理需要使用的值。
                    str(entry.get("code") or "").strip(): entry # 调用这行代码对应的处理能力，推进当前业务流程。
                    for entry in list(current.get("candidate_stocks") or [])  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if str(entry.get("code") or "").strip()  # 判断 str(entry.get("code") or "").strip()，决定是否进入这个处理分支。
                }
                rebuilt_stocks: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
                selected_focus_set = {str(value or "").strip() for value in list(current.get("a_share_sectors") or []) if str(value or "").strip()} # 设置 selected_focus_set，保存后续处理需要使用的值。
                for idx, code in enumerate(selected_codes[:3]):  # 遍历数据集合，逐项执行同一套处理逻辑。
                    stock = allowed_stocks.get(code) # 设置 stock，保存后续处理需要使用的值。
                    if stock is None:  # 判断 stock is None，决定是否进入这个处理分支。
                        continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    rebuilt_stocks.append( # 调用这行代码对应的处理能力，推进当前业务流程。
                        {
                            "code": str(stock.get("code") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "name": str(stock.get("name") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "role": role_labels[min(idx, len(role_labels) - 1)], # 调用这行代码对应的处理能力，推进当前业务流程。
                            "sector": _matched_focus_sector(stock, selected_focus_set) or str(stock.get("sector") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "board": _safe_int(stock.get("board")), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "amount": round(_safe_float(stock.get("amount"), 0.0), 2), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "reason": _trim_text(stock.get("reason"), max_chars=80), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "primary_theme_label": str(stock.get("primary_theme_label") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "theme_alignment_score": _safe_int(stock.get("theme_alignment_score")), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "timing_role": str(stock.get("timing_role") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "leader_status": str(stock.get("leader_status") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "core_eligible": bool(stock.get("core_eligible")), # 调用这行代码对应的处理能力，推进当前业务流程。
                            "theme_note": _trim_text(stock.get("theme_note"), max_chars=120), # 调用这行代码对应的处理能力，推进当前业务流程。
                        }
                    )
                if rebuilt_stocks:  # 判断 rebuilt_stocks，决定是否进入这个处理分支。
                    current["core_stocks"] = rebuilt_stocks # 执行当前语句，完成该位置对应的数据处理或流程控制。
        merged.append(current) # 调用这行代码对应的处理能力，推进当前业务流程。
    return merged  # 返回当前函数的处理结果或页面要渲染的结构。


def _signal_value(rows: list[dict[str, Any]], keyword: str) -> dict[str, Any] | None:  # 定义 _signal_value 函数，把这段可复用处理逻辑集中封装。
    lowered = keyword.lower() # 设置 lowered，保存后续处理需要使用的值。
    for row in rows:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if lowered in str(row.get("name") or "").lower():  # 判断 lowered in str(row.get("name") or "").lower()，决定是否进入这个处理分支。
            return row  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _mapping_stock_line(item: dict[str, Any]) -> str:  # 定义 _mapping_stock_line 函数，把这段可复用处理逻辑集中封装。
    stocks = list(item.get("core_stocks") or []) # 设置 stocks，保存后续处理需要使用的值。
    if not stocks:  # 判断 not stocks，决定是否进入这个处理分支。
        return "暂无足够匹配的A股核心股，盘前以板块竞价强弱为主。"  # 返回当前函数的处理结果或页面要渲染的结构。
    return "；".join(  # 返回当前函数的处理结果或页面要渲染的结构。
        f"{stock['role']} {stock['name']}({stock['code']})" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        for stock in stocks[:3]  # 遍历数据集合，逐项执行同一套处理逻辑。
        if stock.get("name") and stock.get("code")  # 判断 stock.get("name") and stock.get("code")，决定是否进入这个处理分支。
    )


def _build_fallback_close_report(  # 定义 _build_fallback_close_report 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    negative_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_indices = _rows(payload.get("us_indices")) # 设置 us_indices，保存后续处理需要使用的值。
    rates = _rows(payload.get("rates")) # 设置 rates，保存后续处理需要使用的值。
    fx_rows = _rows(payload.get("fx")) # 设置 fx_rows，保存后续处理需要使用的值。
    sector_winners = _rows(payload.get("us_sector_winners")) # 设置 sector_winners，保存后续处理需要使用的值。
    sector_losers = _rows(payload.get("us_sector_losers")) # 设置 sector_losers，保存后续处理需要使用的值。
    industry_winners = _rows(payload.get("us_industry_winners")) # 设置 industry_winners，保存后续处理需要使用的值。
    industry_losers = _rows(payload.get("us_industry_losers")) # 设置 industry_losers，保存后续处理需要使用的值。

    sp500 = _signal_value(us_indices, "标普") # 设置 sp500，保存后续处理需要使用的值。
    nasdaq = _signal_value(us_indices, "纳斯") # 设置 nasdaq，保存后续处理需要使用的值。
    dow = _signal_value(us_indices, "道琼") # 设置 dow，保存后续处理需要使用的值。
    us10y = _signal_value(rates, "美国10Y") # 设置 us10y，保存后续处理需要使用的值。
    fx_main = fx_rows[0] if fx_rows else None # 设置 fx_main，保存后续处理需要使用的值。

    headline = "结构分化" # 设置 headline，保存后续处理需要使用的值。
    if sum(1 for row in us_indices if str(row.get("status")) == "up") >= 2:  # 判断 sum(1 for row in us_indices if str(row.get("status")) == "up") >= 2，决定是否进入这个处理分支。
        headline = "风险偏好修复" # 设置 headline，保存后续处理需要使用的值。
    elif sum(1 for row in us_indices if str(row.get("status")) == "down") >= 2:  # 判断 sum(1 for row in us_indices if str(row.get("status")) == "down") >= 2，决定是否进入这个处理分支。
        headline = "风险偏好承压" # 设置 headline，保存后续处理需要使用的值。

    lines = [ # 设置 lines，保存后续处理需要使用的值。
        f"# 隔夜美股至A股收盘映射报告（{trade_date}开盘）", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 隔夜一句话结论", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"- A股交易日为 `{trade_date}`，对应美股收盘为 `{us_trade_date}`。隔夜整体呈现 `{headline}`，盘前优先看 {'、'.join(item['theme'] for item in positive_mappings[:3]) or '强势方向'}，同时警惕 {'、'.join(item['theme'] for item in negative_mappings[:2]) or '外部风险线'}。", # 调用这行代码对应的处理能力，推进当前业务流程。
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 昨夜美股总览", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        (
            f"- 三大指数：{sp500['name']} {sp500['change']}，{nasdaq['name']} {nasdaq['change']}，{dow['name']} {dow['change']}。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if sp500 and nasdaq and dow  # 判断 sp500 and nasdaq and dow，决定是否进入这个处理分支。
            else "- 三大指数：当前仅拿到部分指数快照。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        (
            f"- 利率与汇率：美国10Y {us10y['value']}（{us10y['change']}），{fx_main['name']} {fx_main['value']}（{fx_main['change']}）。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if us10y and fx_main  # 判断 us10y and fx_main，决定是否进入这个处理分支。
            else "- 利率与汇率：当前仅拿到部分基础快照。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        (
            f"- 板块最强：{sector_winners[0]['sector']} {sector_winners[0]['change_pct']:+.2f}%；行业最强：{industry_winners[0]['industry']} {industry_winners[0]['change_pct']:+.2f}%。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if sector_winners and industry_winners  # 判断 sector_winners and industry_winners，决定是否进入这个处理分支。
            else "- 板块与行业：当前仅拿到部分强弱快照。"  # 处理上一个条件不成立时的备用逻辑。
        ),
        (
            f"- 板块最弱：{sector_losers[0]['sector']} {sector_losers[0]['change_pct']:+.2f}%；行业最弱：{industry_losers[0]['industry']} {industry_losers[0]['change_pct']:+.2f}%。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if sector_losers and industry_losers  # 判断 sector_losers and industry_losers，决定是否进入这个处理分支。
            else ""  # 处理上一个条件不成立时的备用逻辑。
        ),
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## A股正向映射", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]

    if positive_mappings:  # 判断 positive_mappings，决定是否进入这个处理分支。
        for item in positive_mappings[:4]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            sectors = "、".join(item.get("a_share_sectors", [])[:3]) or str(item.get("a_share_sector_hint") or "") # 设置 sectors，保存后续处理需要使用的值。
            lines.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
                [
                    f"### {item['theme']}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"- 隔夜驱动：{item.get('us_driver') or item.get('summary')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- A股映射：{sectors}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"- 核心股：{_mapping_stock_line(item)}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 盘前确认：{'；'.join(item.get('watch_points', [])[:2]) or '先看竞价强弱和板块扩散。'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 风险提示：{'；'.join(item.get('risks', [])[:2]) or '若量能不足则映射容易减弱。'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ]
            )
    else:  # 处理上一个条件不成立时的备用逻辑。
        lines.extend(["- 暂无足够清晰的隔夜正向映射，盘前以竞价筛选为主。", ""]) # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.append("## A股负向映射") # 调用这行代码对应的处理能力，推进当前业务流程。
    if negative_mappings:  # 判断 negative_mappings，决定是否进入这个处理分支。
        for item in negative_mappings[:3]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            sectors = "、".join(item.get("a_share_sectors", [])[:3]) or str(item.get("a_share_sector_hint") or "") # 设置 sectors，保存后续处理需要使用的值。
            lines.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
                [
                    f"### {item['theme']}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"- 隔夜驱动：{item.get('us_driver') or item.get('summary')}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- A股警惕：{sectors}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"- 重点股：{_mapping_stock_line(item)}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 观察点：{'；'.join(item.get('watch_points', [])[:2]) or '注意低开与承接。'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 风险提示：{'；'.join(item.get('risks', [])[:2]) or '若A股走独立主线，负向映射会钝化。'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ]
            )
    else:  # 处理上一个条件不成立时的备用逻辑。
        lines.extend(["- 暂无明确的外部负向压制主线，重点看A股自身情绪承接。", ""]) # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
        [
            "## A股核心股观察", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            *[
                f"- {item['theme']}：{_mapping_stock_line(item)}" # 调用这行代码对应的处理能力，推进当前业务流程。
                for item in (positive_mappings[:3] + negative_mappings[:2])  # 遍历数据集合，逐项执行同一套处理逻辑。
            ],
            "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## 盘前确认点", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "- 先看最强映射方向是否竞价高开并伴随扩散，而不是只看单一个股高开。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "- 再看中军成交和龙头承接，确认外围驱动是否真正传导到A股主线。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "- 若最弱映射方向出现低开走弱且无人修复，说明外围负反馈仍在延续。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "## 风险提示", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "- 外围映射是盘前参考，不等于A股一定照搬；若A股内部主线更强，外围影响会被弱化。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "- 若隔夜强势只停留在个别美股而没有板块扩散，则A股映射强度通常有限。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ]
    )
    return "\n".join(line for line in lines if line is not None).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _render_market_move_lines(  # 定义 _render_market_move_lines 函数，把这段可复用处理逻辑集中封装。
    rows: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    label_key: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    extra_key: str | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_items: int = 3, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> list[str]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    lines: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for row in rows[:max_items]:  # 遍历数据集合，逐项执行同一套处理逻辑。
        label = str(row.get(label_key) or "").strip() # 设置 label，保存后续处理需要使用的值。
        if not label:  # 判断 not label，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        pct = _safe_float(row.get("change_pct"), 0.0) # 设置 pct，保存后续处理需要使用的值。
        reason = _trim_text(row.get("reason"), max_chars=160) # 设置 reason，保存后续处理需要使用的值。
        extra = str(row.get(extra_key) or "").strip() if extra_key else "" # 设置 extra，保存后续处理需要使用的值。
        detail = f"{label} {pct:+.2f}%" # 设置 detail，保存后续处理需要使用的值。
        if extra:  # 判断 extra，决定是否进入这个处理分支。
            detail += f" | {extra}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if reason:  # 判断 reason，决定是否进入这个处理分支。
            detail += f" | 催化：{reason}" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        lines.append(f"- {detail}") # 调用这行代码对应的处理能力，推进当前业务流程。
    return lines  # 返回当前函数的处理结果或页面要渲染的结构。


def _render_close_report(  # 定义 _render_close_report 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    positive_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    negative_mappings: list[dict[str, Any]], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    llm_payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> str: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    fallback = _build_fallback_close_report( # 设置 fallback，保存后续处理需要使用的值。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        positive_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        negative_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    executive_summary = _trim_text(llm_payload.get("executive_summary"), max_chars=260) # 设置 executive_summary，保存后续处理需要使用的值。
    market_overview = _trim_text(llm_payload.get("market_overview"), max_chars=320) # 设置 market_overview，保存后续处理需要使用的值。
    pre_market_checks = _unique_strings([str(item) for item in list(llm_payload.get("pre_market_checks") or [])])[:5] # 设置 pre_market_checks，保存后续处理需要使用的值。
    risk_notes = _unique_strings([str(item) for item in list(llm_payload.get("risk_notes") or [])])[:4] # 设置 risk_notes，保存后续处理需要使用的值。

    us_indices = _rows(payload.get("us_indices")) # 设置 us_indices，保存后续处理需要使用的值。
    rates = _rows(payload.get("rates")) # 设置 rates，保存后续处理需要使用的值。
    fx_rows = _rows(payload.get("fx")) # 设置 fx_rows，保存后续处理需要使用的值。
    sector_winners = _rows(payload.get("us_sector_winners")) # 设置 sector_winners，保存后续处理需要使用的值。
    sector_losers = _rows(payload.get("us_sector_losers")) # 设置 sector_losers，保存后续处理需要使用的值。
    industry_winners = _rows(payload.get("us_industry_winners")) # 设置 industry_winners，保存后续处理需要使用的值。
    industry_losers = _rows(payload.get("us_industry_losers")) # 设置 industry_losers，保存后续处理需要使用的值。

    sp500 = _signal_value(us_indices, "标普") or _signal_value(us_indices, "sp") # 设置 sp500，保存后续处理需要使用的值。
    nasdaq = _signal_value(us_indices, "纳斯") or _signal_value(us_indices, "nas") # 设置 nasdaq，保存后续处理需要使用的值。
    dow = _signal_value(us_indices, "道琼") or _signal_value(us_indices, "dow") # 设置 dow，保存后续处理需要使用的值。
    us10y = _signal_value(rates, "美国10Y") or _signal_value(rates, "10y") # 设置 us10y，保存后续处理需要使用的值。
    fx_main = fx_rows[0] if fx_rows else None # 设置 fx_main，保存后续处理需要使用的值。

    headline = executive_summary or "" # 设置 headline，保存后续处理需要使用的值。
    if not headline:  # 判断 not headline，决定是否进入这个处理分支。
        headline = fallback.splitlines()[3].lstrip("- ").strip() if len(fallback.splitlines()) >= 4 else "" # 设置 headline，保存后续处理需要使用的值。

    focus_trade_date = str(payload.get("a_share_focus_date") or _strict_prev_trade_day(trade_date)) # 设置 focus_trade_date，保存后续处理需要使用的值。

    lines = [ # 设置 lines，保存后续处理需要使用的值。
        f"# 隔夜美股至A股收盘映射报告（{trade_date}开盘）", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 隔夜一句话结论", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        f"- {headline or '隔夜外围变量已整理完毕，盘前优先看正负映射主线与核心股竞价反馈。'}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "## 昨夜美股大总结", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ]

    if sp500 and nasdaq and dow:  # 判断 sp500 and nasdaq and dow，决定是否进入这个处理分支。
        lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            f"- 三大指数：{sp500['name']} {sp500['change']}，{nasdaq['name']} {nasdaq['change']}，{dow['name']} {dow['change']}。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    if us10y and fx_main:  # 判断 us10y and fx_main，决定是否进入这个处理分支。
        lines.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            f"- 利率汇率：美国10Y {us10y['value']}（{us10y['change']}），{fx_main['name']} {fx_main['value']}（{fx_main['change']}）。" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    if market_overview:  # 判断 market_overview，决定是否进入这个处理分支。
        lines.append(f"- {market_overview}") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.append(f"- A股交易日 `{trade_date}` 对应的美股收盘日为 `{us_trade_date}`，A股映射参考日为 `{focus_trade_date}`。") # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.extend(["", "## 美股最强板块与催化"]) # 调用这行代码对应的处理能力，推进当前业务流程。
    strongest_lines = _render_market_move_lines(sector_winners, label_key="sector") + _render_market_move_lines( # 设置 strongest_lines，保存后续处理需要使用的值。
        industry_winners, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        label_key="industry", # 设置 label_key，保存后续处理需要使用的值。
        extra_key="sector", # 设置 extra_key，保存后续处理需要使用的值。
    )
    lines.extend(strongest_lines[:6] or ["- 当前未拿到完整的强势板块/行业归档。"]) # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.extend(["", "## 美股最弱板块与压制"]) # 调用这行代码对应的处理能力，推进当前业务流程。
    weakest_lines = _render_market_move_lines(sector_losers, label_key="sector") + _render_market_move_lines( # 设置 weakest_lines，保存后续处理需要使用的值。
        industry_losers, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        label_key="industry", # 设置 label_key，保存后续处理需要使用的值。
        extra_key="sector", # 设置 extra_key，保存后续处理需要使用的值。
    )
    lines.extend(weakest_lines[:6] or ["- 当前未拿到完整的弱势板块/行业归档。"]) # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.extend(["", "## A股正向映射"]) # 调用这行代码对应的处理能力，推进当前业务流程。
    if positive_mappings:  # 判断 positive_mappings，决定是否进入这个处理分支。
        for item in positive_mappings[:4]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            sectors = "、".join(item.get("a_share_sectors", [])[:3]) or str(item.get("a_share_sector_hint") or "") # 设置 sectors，保存后续处理需要使用的值。
            lines.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
                [
                    f"### {item['theme']}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"- 隔夜驱动：{item.get('us_driver') or item.get('summary') or '--'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- A股映射板块：{sectors or '--'}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"- A股核心股：{_mapping_stock_line(item)}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 盘前确认：{'；'.join(item.get('watch_points', [])[:3]) or '--'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 风险：{'；'.join(item.get('risks', [])[:3]) or '--'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ]
            )
    else:  # 处理上一个条件不成立时的备用逻辑。
        lines.extend(["- 暂无足够清晰的正向映射主线。", ""]) # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.append("## A股负向映射") # 调用这行代码对应的处理能力，推进当前业务流程。
    if negative_mappings:  # 判断 negative_mappings，决定是否进入这个处理分支。
        for item in negative_mappings[:4]:  # 遍历数据集合，逐项执行同一套处理逻辑。
            sectors = "、".join(item.get("a_share_sectors", [])[:3]) or str(item.get("a_share_sector_hint") or "") # 设置 sectors，保存后续处理需要使用的值。
            lines.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
                [
                    f"### {item['theme']}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"- 隔夜驱动：{item.get('us_driver') or item.get('summary') or '--'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 压制板块：{sectors or '--'}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    f"- 重点观察股：{_mapping_stock_line(item)}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 盘前确认：{'；'.join(item.get('watch_points', [])[:3]) or '--'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    f"- 风险：{'；'.join(item.get('risks', [])[:3]) or '--'}", # 调用这行代码对应的处理能力，推进当前业务流程。
                    "", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                ]
            )
    else:  # 处理上一个条件不成立时的备用逻辑。
        lines.extend(["- 暂无明确的外围负向压制主线。", ""]) # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.append("## A股核心股观察") # 调用这行代码对应的处理能力，推进当前业务流程。
    for item in (positive_mappings[:3] + negative_mappings[:2]):  # 遍历数据集合，逐项执行同一套处理逻辑。
        lines.append(f"- {item['theme']}：{_mapping_stock_line(item)}") # 调用这行代码对应的处理能力，推进当前业务流程。

    lines.extend(["", "## 明日盘前确认点"]) # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.extend([f"- {text}" for text in pre_market_checks] or [ # 调用这行代码对应的处理能力，推进当前业务流程。
        "- 先看最强映射方向是否在竞价阶段出现高开和扩散，而不是只拉单一标的。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "- 再看中军与龙头是否同步承接，确认外围驱动有没有真正传导到A股主线。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "- 若负向映射方向低开走弱且缺乏修复，说明外围压制仍在延续。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ])

    lines.extend(["", "## 风险提示"]) # 调用这行代码对应的处理能力，推进当前业务流程。
    lines.extend([f"- {text}" for text in risk_notes] or [ # 调用这行代码对应的处理能力，推进当前业务流程。
        "- 外围映射用于盘前参考，不等于A股必然照搬；若A股内部主线更强，外围影响会被削弱。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "- 若隔夜强势仅停留在个别美股、没有板块扩散，A股映射强度通常有限。", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ])
    return "\n".join(lines).strip()  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_source_rows(payload: dict[str, Any], evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:  # 定义 _build_source_rows 函数，把这段可复用处理逻辑集中封装。
    rows: list[dict[str, Any]] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if payload.get("market_board_source"):  # 判断 payload.get("market_board_source")，决定是否进入这个处理分支。
        rows.extend( # 调用这行代码对应的处理能力，推进当前业务流程。
            [
                {"title": "TradingView 美股板块快照", "url": TRADINGVIEW_SECTOR_URL, "source": "TradingView", "published_at": ""}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                {"title": "TradingView 美股行业快照", "url": TRADINGVIEW_INDUSTRY_URL, "source": "TradingView", "published_at": ""}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ]
        )

    seen_urls = {row["url"] for row in rows} # 设置 seen_urls，保存后续处理需要使用的值。
    for item in evidence:  # 遍历数据集合，逐项执行同一套处理逻辑。
        url = str(item.get("url") or "").strip() # 设置 url，保存后续处理需要使用的值。
        if not url or url in seen_urls:  # 判断 not url or url in seen_urls，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen_urls.add(url) # 调用这行代码对应的处理能力，推进当前业务流程。
        rows.append( # 调用这行代码对应的处理能力，推进当前业务流程。
            {
                "title": str(item.get("title") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "url": url, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                "source": str(item.get("source") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
                "published_at": str(item.get("published_at") or "").strip(), # 调用这行代码对应的处理能力，推进当前业务流程。
            }
        )
        if len(rows) >= 18:  # 判断 len(rows) >= 18，决定是否进入这个处理分支。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return rows  # 返回当前函数的处理结果或页面要渲染的结构。


async def _enhance_payload(trade_date: str, us_trade_date: str, payload: dict[str, Any]) -> dict[str, Any]:  # 定义 _enhance_payload 函数，把这段可复用处理逻辑集中封装。
    enriched = dict(_repair(payload or {})) # 设置 enriched，保存后续处理需要使用的值。
    focus_trade_date = _strict_prev_trade_day(trade_date) # 设置 focus_trade_date，保存后续处理需要使用的值。
    a_share_ctx = await asyncio.to_thread(_load_a_share_reference_context, focus_trade_date) # 设置 a_share_ctx，保存后续处理需要使用的值。
    positive_mappings, negative_mappings = _build_mapping_candidates(focus_trade_date, enriched, a_share_ctx) # 调用这行代码对应的处理能力，推进当前业务流程。

    evidence = await _collect_report_evidence(us_trade_date, enriched, positive_mappings, negative_mappings) # 设置 evidence，保存后续处理需要使用的值。
    _attach_market_reasons(enriched, evidence) # 调用这行代码对应的处理能力，推进当前业务流程。
    _apply_market_reason_summaries( # 调用这行代码对应的处理能力，推进当前业务流程。
        enriched, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        await _generate_market_reason_summaries(enriched, evidence),  # 等待异步任务完成，再继续执行后面的逻辑。
    )
    refinement_payload = await _refine_mapping_candidates_with_longcat( # 设置 refinement_payload，保存后续处理需要使用的值。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        positive_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        negative_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        evidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    positive_mappings = _merge_mapping_updates(positive_mappings, list(refinement_payload.get("positive_mappings") or [])) # 设置 positive_mappings，保存后续处理需要使用的值。
    negative_mappings = _merge_mapping_updates(negative_mappings, list(refinement_payload.get("negative_mappings") or [])) # 设置 negative_mappings，保存后续处理需要使用的值。
    llm_payload = await _generate_llm_close_report( # 设置 llm_payload，保存后续处理需要使用的值。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        enriched, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        positive_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        negative_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        a_share_ctx, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        evidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    positive_mappings = _merge_mapping_updates(positive_mappings, list(llm_payload.get("positive_mappings") or [])) # 设置 positive_mappings，保存后续处理需要使用的值。
    negative_mappings = _merge_mapping_updates(negative_mappings, list(llm_payload.get("negative_mappings") or [])) # 设置 negative_mappings，保存后续处理需要使用的值。
    enriched["a_share_focus_date"] = focus_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    report_markdown = _render_close_report( # 设置 report_markdown，保存后续处理需要使用的值。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        enriched, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        positive_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        negative_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        llm_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )

    enriched.update( # 调用这行代码对应的处理能力，推进当前业务流程。
        {
            "archive_version": ARCHIVE_VERSION, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a_share_focus_date": focus_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "positive_mappings": positive_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "negative_mappings": negative_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "report_evidence": evidence, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report": _repair_text(report_markdown), # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_close_report_generated_at": _now_bj().strftime(TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_close_report_us_trade_date": us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report_sources": _build_source_rows(enriched, evidence), # 调用这行代码对应的处理能力，推进当前业务流程。
            "final_sync_at": _now_bj().strftime(TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
        }
    )
    return enriched  # 返回当前函数的处理结果或页面要渲染的结构。


async def _collect_base_payload(  # 定义 _collect_base_payload 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    previous_payload: dict[str, Any] | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any] = dict(_blank_payload(trade_date)) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload.update(_repair(previous_payload or {})) # 调用这行代码对应的处理能力，推进当前业务流程。

    focus_trade_date = _strict_prev_trade_day(trade_date) # 设置 focus_trade_date，保存后续处理需要使用的值。
    a_share_ctx = await asyncio.to_thread(_load_a_share_reference_context, focus_trade_date) # 设置 a_share_ctx，保存后续处理需要使用的值。
    missing_sections = set(_payload_missing_sections(payload)) # 设置 missing_sections，保存后续处理需要使用的值。

    if not previous_payload or "us_sector_snapshot" in missing_sections or "us_industry_snapshot" in missing_sections:  # 判断 not previous_payload or "us_sector_snapshot" in missing_sections or "us_industry_snapshot" in missing_sections，决定是否进入这个处理分支。
        market_board = await asyncio.to_thread(_fetch_market_board_snapshot) # 设置 market_board，保存后续处理需要使用的值。
        payload["market_board_source"] = str(market_board.get("market_board_source") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
        payload["us_sector_winners"] = _rows(market_board.get("us_sector_winners")) # 调用这行代码对应的处理能力，推进当前业务流程。
        payload["us_sector_losers"] = _rows(market_board.get("us_sector_losers")) # 调用这行代码对应的处理能力，推进当前业务流程。
        payload["us_industry_winners"] = _rows(market_board.get("us_industry_winners")) # 调用这行代码对应的处理能力，推进当前业务流程。
        payload["us_industry_losers"] = _rows(market_board.get("us_industry_losers")) # 调用这行代码对应的处理能力，推进当前业务流程。

    if not previous_payload or "us_indices" in missing_sections:  # 判断 not previous_payload or "us_indices" in missing_sections，决定是否进入这个处理分支。
        payload["us_indices"] = await _fetch_us_indices() # 等待异步调用完成，再继续处理返回数据。
    if not previous_payload or "rates" in missing_sections:  # 判断 not previous_payload or "rates" in missing_sections，决定是否进入这个处理分支。
        payload["rates"] = await _fetch_rates() # 等待异步调用完成，再继续处理返回数据。
    if not previous_payload or "fx" in missing_sections:  # 判断 not previous_payload or "fx" in missing_sections，决定是否进入这个处理分支。
        payload["fx"] = await _fetch_fx() # 等待异步调用完成，再继续处理返回数据。

    payload["archive_version"] = ARCHIVE_VERSION # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload["as_of"] = _now_bj().strftime(TIME_FMT) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["trade_date"] = trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload["us_close_report_us_trade_date"] = us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload["a_share_focus_date"] = focus_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload["a_share_context_ready"] = _has_a_share_reference_context(a_share_ctx) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["missing_sections"] = _payload_missing_sections(payload) # 调用这行代码对应的处理能力，推进当前业务流程。
    payload["archive_state"] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ARCHIVE_STATE_READY if not payload["missing_sections"] else ARCHIVE_STATE_COLLECTING # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    payload["analysis_trigger"] = "" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload["finalized"] = False # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


async def _build_analysis_payload(  # 定义 _build_analysis_payload 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    base_payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    analysis_trigger: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload = dict(_repair(base_payload or {})) # 设置 payload，保存后续处理需要使用的值。
    payload["archive_state"] = ARCHIVE_STATE_ANALYZING # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload["analysis_trigger"] = analysis_trigger # 执行当前语句，完成该位置对应的数据处理或流程控制。
    enriched = await _enhance_payload(trade_date, us_trade_date, payload) # 设置 enriched，保存后续处理需要使用的值。
    enriched["archive_state"] = ARCHIVE_STATE_COMPLETED # 执行当前语句，完成该位置对应的数据处理或流程控制。
    enriched["analysis_trigger"] = analysis_trigger # 执行当前语句，完成该位置对应的数据处理或流程控制。
    enriched["finalized"] = True # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return enriched  # 返回当前函数的处理结果或页面要渲染的结构。


async def _build_fallback_analysis_payload(  # 定义 _build_fallback_analysis_payload 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    base_payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    analysis_trigger: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload = dict(_repair(base_payload or {})) # 设置 payload，保存后续处理需要使用的值。
    focus_trade_date = str(payload.get("a_share_focus_date") or _strict_prev_trade_day(trade_date)) # 设置 focus_trade_date，保存后续处理需要使用的值。
    a_share_ctx = await asyncio.to_thread(_load_a_share_reference_context, focus_trade_date) # 设置 a_share_ctx，保存后续处理需要使用的值。
    positive_mappings, negative_mappings = _build_mapping_candidates(focus_trade_date, payload, a_share_ctx) # 调用这行代码对应的处理能力，推进当前业务流程。
    report_markdown = _render_close_report( # 设置 report_markdown，保存后续处理需要使用的值。
        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        positive_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        negative_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        {}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    payload.update( # 调用这行代码对应的处理能力，推进当前业务流程。
        {
            "archive_version": ARCHIVE_VERSION, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a_share_focus_date": focus_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "a_share_context_ready": _has_a_share_reference_context(a_share_ctx), # 调用这行代码对应的处理能力，推进当前业务流程。
            "positive_mappings": positive_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "negative_mappings": negative_mappings, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "report_evidence": [], # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report": _repair_text(report_markdown), # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_close_report_generated_at": _now_bj().strftime(TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
            "us_close_report_us_trade_date": us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "us_close_report_sources": _build_source_rows(payload, []), # 调用这行代码对应的处理能力，推进当前业务流程。
            "final_sync_at": _now_bj().strftime(TIME_FMT), # 调用这行代码对应的处理能力，推进当前业务流程。
            "archive_state": ARCHIVE_STATE_COMPLETED, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "analysis_trigger": analysis_trigger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "finalized": True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
    )
    return payload  # 返回当前函数的处理结果或页面要渲染的结构。


def _normalize_payload(trade_date: str, payload: dict[str, Any], *, finalized: bool) -> dict[str, Any]:  # 定义 _normalize_payload 函数，把这段可复用处理逻辑集中封装。
    normalized = dict(_blank_payload(trade_date)) # 设置 normalized，保存后续处理需要使用的值。
    normalized.update(_repair(payload or {})) # 调用这行代码对应的处理能力，推进当前业务流程。

    for key in (  # 遍历数据集合，逐项执行同一套处理逻辑。
        "us_indices", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "rates", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "fx", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_sector_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_winners", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_industry_losers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "positive_mappings", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "negative_mappings", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "report_evidence", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_close_report_sources", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        value = normalized.get(key) # 设置 value，保存后续处理需要使用的值。
        normalized[key] = value if isinstance(value, list) else [] # 调用这行代码对应的处理能力，推进当前业务流程。

    if not normalized.get("us_close_report_us_trade_date"):  # 判断 not normalized.get("us_close_report_us_trade_date")，决定是否进入这个处理分支。
        normalized["us_close_report_us_trade_date"] = _previous_weekday(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    if not normalized.get("a_share_focus_date"):  # 判断 not normalized.get("a_share_focus_date")，决定是否进入这个处理分支。
        normalized["a_share_focus_date"] = _strict_prev_trade_day(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    normalized["a_share_context_ready"] = bool(normalized.get("a_share_context_ready")) # 调用这行代码对应的处理能力，推进当前业务流程。
    if not normalized.get("us_close_report_sources"):  # 判断 not normalized.get("us_close_report_sources")，决定是否进入这个处理分支。
        normalized["us_close_report_sources"] = _build_source_rows(normalized, _rows(normalized.get("report_evidence"))) # 调用这行代码对应的处理能力，推进当前业务流程。
    missing_sections = _payload_missing_sections(normalized) # 设置 missing_sections，保存后续处理需要使用的值。
    normalized["missing_sections"] = missing_sections # 执行当前语句，完成该位置对应的数据处理或流程控制。
    normalized["finalized"] = bool(finalized) # 调用这行代码对应的处理能力，推进当前业务流程。
    archive_state = str((payload or {}).get("archive_state") or "").strip() # 设置 archive_state，保存后续处理需要使用的值。
    if archive_state not in {  # 判断 archive_state not in {，决定是否进入这个处理分支。
        ARCHIVE_STATE_PENDING, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ARCHIVE_STATE_COLLECTING, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ARCHIVE_STATE_READY, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ARCHIVE_STATE_READY_FORCED, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ARCHIVE_STATE_ANALYZING, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ARCHIVE_STATE_COMPLETED, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        archive_state = ARCHIVE_STATE_COMPLETED if finalized else ( # 设置 archive_state，保存后续处理需要使用的值。
            ARCHIVE_STATE_READY if not missing_sections else ARCHIVE_STATE_COLLECTING # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    normalized["archive_state"] = archive_state # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if normalized["finalized"]:  # 判断 normalized["finalized"]，决定是否进入这个处理分支。
        if not normalized.get("final_sync_at"):  # 判断 not normalized.get("final_sync_at")，决定是否进入这个处理分支。
            normalized["final_sync_at"] = str(normalized.get("us_close_report_generated_at") or normalized.get("as_of") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
    else:  # 处理上一个条件不成立时的备用逻辑。
        normalized["final_sync_at"] = str(normalized.get("final_sync_at") or "") # 调用这行代码对应的处理能力，推进当前业务流程。
    return normalized  # 返回当前函数的处理结果或页面要渲染的结构。


def _to_response(trade_date: str, payload: dict[str, Any], *, finalized: bool) -> dict[str, Any]:  # 定义 _to_response 函数，把这段可复用处理逻辑集中封装。
    normalized = _normalize_payload(trade_date, payload, finalized=finalized) # 设置 normalized，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "as_of": str(normalized.get("as_of") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "trade_date": trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "finalized": bool(normalized.get("finalized")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "archive_state": str(normalized.get("archive_state") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "final_sync_at": str(normalized.get("final_sync_at") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report": str(normalized.get("us_close_report") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_generated_at": str(normalized.get("us_close_report_generated_at") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_us_trade_date": str(normalized.get("us_close_report_us_trade_date") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_close_report_sources": list(normalized.get("us_close_report_sources") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
        "market_board_source": str(normalized.get("market_board_source") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_indices": _rows(normalized.get("us_indices")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "rates": _rows(normalized.get("rates")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "fx": _rows(normalized.get("fx")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_sector_winners": _rows(normalized.get("us_sector_winners")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_sector_losers": _rows(normalized.get("us_sector_losers")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_industry_winners": _rows(normalized.get("us_industry_winners")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "us_industry_losers": _rows(normalized.get("us_industry_losers")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "a_share_focus_date": str(normalized.get("a_share_focus_date") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "positive_mappings": list(normalized.get("positive_mappings") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
        "negative_mappings": list(normalized.get("negative_mappings") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
        "missing_sections": list(normalized.get("missing_sections") or []), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def _latest_expected_trade_date(now_bj: datetime) -> str:  # 定义 _latest_expected_trade_date 函数，把这段可复用处理逻辑集中封装。
    us_trade_date = _latest_closed_us_trade_date(now_bj) # 设置 us_trade_date，保存后续处理需要使用的值。
    return _strict_next_trade_day(us_trade_date)  # 返回当前函数的处理结果或页面要渲染的结构。


def _next_cycle_start_after(now_bj: datetime) -> datetime:  # 定义 _next_cycle_start_after 函数，把这段可复用处理逻辑集中封装。
    current_us_trade_date = _latest_closed_us_trade_date(now_bj) # 设置 current_us_trade_date，保存后续处理需要使用的值。
    current_cycle_start = _collection_start_at(current_us_trade_date) # 设置 current_cycle_start，保存后续处理需要使用的值。
    if now_bj < current_cycle_start:  # 判断 now_bj < current_cycle_start，决定是否进入这个处理分支。
        return current_cycle_start  # 返回当前函数的处理结果或页面要渲染的结构。
    return _collection_start_at(_next_weekday(current_us_trade_date))  # 返回当前函数的处理结果或页面要渲染的结构。


def _blank_archive_state(now_bj: datetime, *, start_at: datetime, deadline_at: datetime) -> str:  # 定义 _blank_archive_state 函数，把这段可复用处理逻辑集中封装。
    if now_bj < start_at:  # 判断 now_bj < start_at，决定是否进入这个处理分支。
        return ARCHIVE_STATE_PENDING  # 返回当前函数的处理结果或页面要渲染的结构。
    if now_bj < deadline_at:  # 判断 now_bj < deadline_at，决定是否进入这个处理分支。
        return ARCHIVE_STATE_COLLECTING  # 返回当前函数的处理结果或页面要渲染的结构。
    return ARCHIVE_STATE_READY_FORCED  # 返回当前函数的处理结果或页面要渲染的结构。


async def _run_analysis_once(  # 定义 _run_analysis_once 函数，把这段可复用处理逻辑集中封装。
    trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    payload: dict[str, Any], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    analysis_trigger: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    analysis_base = dict(_repair(payload or {})) # 设置 analysis_base，保存后续处理需要使用的值。
    analysis_base["archive_state"] = ARCHIVE_STATE_ANALYZING # 执行当前语句，完成该位置对应的数据处理或流程控制。
    analysis_base["analysis_trigger"] = analysis_trigger # 执行当前语句，完成该位置对应的数据处理或流程控制。
    await asyncio.to_thread(_save_snapshot, trade_date, analysis_base, False)  # 等待异步任务完成，再继续执行后面的逻辑。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        analyzed = await _build_analysis_payload( # 设置 analyzed，保存后续处理需要使用的值。
            trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis_base, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis_trigger=analysis_trigger, # 设置 analysis_trigger，保存后续处理需要使用的值。
        )
    except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning(  # 记录运行日志，用于观察流程状态和排查问题。
            "external wind archive analysis fallback trade_date=%s trigger=%s error=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis_trigger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            exc, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        analyzed = await _build_fallback_analysis_payload( # 设置 analyzed，保存后续处理需要使用的值。
            trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis_base, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis_trigger=analysis_trigger, # 设置 analysis_trigger，保存后续处理需要使用的值。
        )
    await asyncio.to_thread(_save_snapshot, trade_date, analyzed, True)  # 等待异步任务完成，再继续执行后面的逻辑。
    focus_trade_date = str(analyzed.get("a_share_focus_date") or _strict_prev_trade_day(trade_date)) # 设置 focus_trade_date，保存后续处理需要使用的值。
    if focus_trade_date:  # 判断 focus_trade_date，决定是否进入这个处理分支。
        await asyncio.to_thread(rebuild_external_catalyst_cache, focus_trade_date)  # 等待异步任务完成，再继续执行后面的逻辑。
    return analyzed  # 返回当前函数的处理结果或页面要渲染的结构。


async def _process_external_archive_cycle(now_bj: datetime) -> int:  # 定义 _process_external_archive_cycle 函数，把这段可复用处理逻辑集中封装。
    trade_date = _latest_expected_trade_date(now_bj) # 设置 trade_date，保存后续处理需要使用的值。
    us_trade_date = _latest_closed_us_trade_date(now_bj) # 设置 us_trade_date，保存后续处理需要使用的值。
    start_at = _collection_start_at(us_trade_date) # 设置 start_at，保存后续处理需要使用的值。
    deadline_at = _analysis_deadline_at(trade_date) # 设置 deadline_at，保存后续处理需要使用的值。

    row, payload = _load_snapshot(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    cycle_matches = row is not None and payload is not None and _snapshot_matches_cycle( # 设置 cycle_matches，保存后续处理需要使用的值。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date=us_trade_date, # 设置 us_trade_date，保存后续处理需要使用的值。
    )
    if not cycle_matches:  # 判断 not cycle_matches，决定是否进入这个处理分支。
        row = None # 设置 row，保存后续处理需要使用的值。
        payload = _blank_payload(trade_date) # 设置 payload，保存后续处理需要使用的值。

    state = _archive_state(payload) # 设置 state，保存后续处理需要使用的值。
    if state == ARCHIVE_STATE_COMPLETED and row is not None:  # 判断 state == ARCHIVE_STATE_COMPLETED and row is not None，决定是否进入这个处理分支。
        return _seconds_until(_next_cycle_start_after(now_bj), now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。

    if now_bj < start_at:  # 判断 now_bj < start_at，决定是否进入这个处理分支。
        return _seconds_until(start_at, now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。

    async with _archive_lock: # 执行当前语句，完成该位置对应的数据处理或流程控制。
        row, payload = _load_snapshot(trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        cycle_matches = row is not None and payload is not None and _snapshot_matches_cycle( # 设置 cycle_matches，保存后续处理需要使用的值。
            payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            us_trade_date=us_trade_date, # 设置 us_trade_date，保存后续处理需要使用的值。
        )
        if not cycle_matches:  # 判断 not cycle_matches，决定是否进入这个处理分支。
            row = None # 设置 row，保存后续处理需要使用的值。
            payload = _blank_payload(trade_date) # 设置 payload，保存后续处理需要使用的值。

        state = _archive_state(payload) # 设置 state，保存后续处理需要使用的值。
        if state == ARCHIVE_STATE_COMPLETED and row is not None:  # 判断 state == ARCHIVE_STATE_COMPLETED and row is not None，决定是否进入这个处理分支。
            return _seconds_until(_next_cycle_start_after(now_bj), now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。

        if state in {ARCHIVE_STATE_READY, ARCHIVE_STATE_READY_FORCED, ARCHIVE_STATE_ANALYZING}:  # 判断 state in {ARCHIVE_STATE_READY, ARCHIVE_STATE_READY_FORCED, ARCHIVE_STATE_ANALYZING}，决定是否进入这个处理分支。
            trigger = str(payload.get("analysis_trigger") or "").strip() or ( # 设置 trigger，保存后续处理需要使用的值。
                ANALYSIS_TRIGGER_DEADLINE # 执行当前语句，完成该位置对应的数据处理或流程控制。
                if str(state) == ARCHIVE_STATE_READY_FORCED  # 判断 str(state) == ARCHIVE_STATE_READY_FORCED，决定是否进入这个处理分支。
                else ANALYSIS_TRIGGER_COMPLETE  # 处理上一个条件不成立时的备用逻辑。
            )
            await _run_analysis_once(  # 等待异步任务完成，再继续执行后面的逻辑。
                trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                payload or {}, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                analysis_trigger=trigger, # 设置 analysis_trigger，保存后续处理需要使用的值。
            )
            logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                "external wind archive finalized trade_date=%s trigger=%s missing=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                trigger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                _payload_missing_sections(payload or {}) or "none", # 调用这行代码对应的处理能力，推进当前业务流程。
            )
            return _seconds_until(_next_cycle_start_after(now_bj), now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。

        if now_bj < deadline_at:  # 判断 now_bj < deadline_at，决定是否进入这个处理分支。
            if row is None or _retry_due(  # 判断 row is None or _retry_due(，决定是否进入这个处理分支。
                row.updated_at, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
                retry_seconds=EXTERNAL_BASE_RETRY_INTERVAL_SECONDS, # 设置 retry_seconds，保存后续处理需要使用的值。
            ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                base_payload = await _collect_base_payload( # 设置 base_payload，保存后续处理需要使用的值。
                    trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    previous_payload=payload, # 设置 previous_payload，保存后续处理需要使用的值。
                )
                await asyncio.to_thread(_save_snapshot, trade_date, base_payload, False)  # 等待异步任务完成，再继续执行后面的逻辑。
                if not base_payload.get("missing_sections"):  # 判断 not base_payload.get("missing_sections")，决定是否进入这个处理分支。
                    await _run_analysis_once(  # 等待异步任务完成，再继续执行后面的逻辑。
                        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        base_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        analysis_trigger=ANALYSIS_TRIGGER_COMPLETE, # 设置 analysis_trigger，保存后续处理需要使用的值。
                    )
                    logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
                        "external wind archive finalized trade_date=%s trigger=%s missing=none", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                        ANALYSIS_TRIGGER_COMPLETE, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    )
                    return _seconds_until(_next_cycle_start_after(now_bj), now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。
                return min(  # 返回当前函数的处理结果或页面要渲染的结构。
                    EXTERNAL_BASE_RETRY_INTERVAL_SECONDS, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    _seconds_until(deadline_at, now_bj), # 调用这行代码对应的处理能力，推进当前业务流程。
                )
            next_retry = _parse_bj_timestamp(row.updated_at) or now_bj # 设置 next_retry，保存后续处理需要使用的值。
            return min(  # 返回当前函数的处理结果或页面要渲染的结构。
                _seconds_until(next_retry + timedelta(seconds=EXTERNAL_BASE_RETRY_INTERVAL_SECONDS), now_bj), # 调用这行代码对应的处理能力，推进当前业务流程。
                _seconds_until(deadline_at, now_bj), # 调用这行代码对应的处理能力，推进当前业务流程。
            )

        needs_final_collect = row is None or state in {ARCHIVE_STATE_PENDING, ARCHIVE_STATE_COLLECTING} # 设置 needs_final_collect，保存后续处理需要使用的值。
        if needs_final_collect:  # 判断 needs_final_collect，决定是否进入这个处理分支。
            payload = await _collect_base_payload( # 设置 payload，保存后续处理需要使用的值。
                trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                previous_payload=payload, # 设置 previous_payload，保存后续处理需要使用的值。
            )

        trigger = ( # 设置 trigger，保存后续处理需要使用的值。
            ANALYSIS_TRIGGER_COMPLETE # 执行当前语句，完成该位置对应的数据处理或流程控制。
            if not _payload_missing_sections(payload or {})  # 判断 not _payload_missing_sections(payload or {})，决定是否进入这个处理分支。
            else ANALYSIS_TRIGGER_DEADLINE  # 处理上一个条件不成立时的备用逻辑。
        )
        payload["archive_state"] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ARCHIVE_STATE_READY if trigger == ANALYSIS_TRIGGER_COMPLETE else ARCHIVE_STATE_READY_FORCED # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        payload["analysis_trigger"] = trigger # 执行当前语句，完成该位置对应的数据处理或流程控制。
        await asyncio.to_thread(_save_snapshot, trade_date, payload, False)  # 等待异步任务完成，再继续执行后面的逻辑。
        await _run_analysis_once(  # 等待异步任务完成，再继续执行后面的逻辑。
            trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            analysis_trigger=trigger, # 设置 analysis_trigger，保存后续处理需要使用的值。
        )
        logger.info(  # 记录运行日志，用于观察流程状态和排查问题。
            "external wind archive finalized trade_date=%s trigger=%s missing=%s", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            trigger, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            _payload_missing_sections(payload or {}) or "none", # 调用这行代码对应的处理能力，推进当前业务流程。
        )
        return _seconds_until(_next_cycle_start_after(now_bj), now_bj)  # 返回当前函数的处理结果或页面要渲染的结构。


def _resolve_admin_target_trade_date(requested_date: str | None) -> tuple[datetime, str, str, str]:  # 定义 _resolve_admin_target_trade_date 函数，把这段可复用处理逻辑集中封装。
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    current_us_trade_date = _latest_closed_us_trade_date(now_bj) # 设置 current_us_trade_date，保存后续处理需要使用的值。
    latest_expected_trade_date = _strict_next_trade_day(current_us_trade_date) # 设置 latest_expected_trade_date，保存后续处理需要使用的值。
    explicit_trade_date = _explicit_trade_date(requested_date) # 设置 explicit_trade_date，保存后续处理需要使用的值。
    target_trade_date = explicit_trade_date or latest_expected_trade_date # 设置 target_trade_date，保存后续处理需要使用的值。
    if explicit_trade_date:  # 判断 explicit_trade_date，决定是否进入这个处理分支。
        if not is_trade_day(target_trade_date):  # 判断 not is_trade_day(target_trade_date)，决定是否进入这个处理分支。
            raise ValueError("外围风向目标日期必须是 A 股交易日")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
        if target_trade_date > latest_expected_trade_date:  # 判断 target_trade_date > latest_expected_trade_date，决定是否进入这个处理分支。
            raise ValueError("外围风向目标日期不能晚于当前可生成的最新交易日")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    target_us_trade_date = ( # 设置 target_us_trade_date，保存后续处理需要使用的值。
        current_us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if target_trade_date == latest_expected_trade_date  # 判断 target_trade_date == latest_expected_trade_date，决定是否进入这个处理分支。
        else _previous_weekday(target_trade_date)  # 处理上一个条件不成立时的备用逻辑。
    )
    return now_bj, current_us_trade_date, latest_expected_trade_date, target_trade_date  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_blank_admin_payload(  # 定义 _build_blank_admin_payload 函数，把这段可复用处理逻辑集中封装。
    *,
    now_bj: datetime, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    latest_expected_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    target_us_trade_date: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict[str, Any]: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    blank = _blank_payload(target_trade_date) # 设置 blank，保存后续处理需要使用的值。
    blank["us_close_report_us_trade_date"] = target_us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    blank["a_share_focus_date"] = _strict_prev_trade_day(target_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    if target_trade_date == latest_expected_trade_date:  # 判断 target_trade_date == latest_expected_trade_date，决定是否进入这个处理分支。
        blank["archive_state"] = _blank_archive_state( # 调用这行代码对应的处理能力，推进当前业务流程。
            now_bj, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            start_at=_collection_start_at(target_us_trade_date), # 设置 start_at，保存后续处理需要使用的值。
            deadline_at=_analysis_deadline_at(target_trade_date), # 设置 deadline_at，保存后续处理需要使用的值。
        )
    else:  # 处理上一个条件不成立时的备用逻辑。
        blank["archive_state"] = ARCHIVE_STATE_PENDING # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return blank  # 返回当前函数的处理结果或页面要渲染的结构。


async def inspect_external_wind_status(*, requested_date: str | None = None) -> dict[str, Any]:  # 定义 inspect_external_wind_status 函数，把这段可复用处理逻辑集中封装。
    now_bj, current_us_trade_date, latest_expected_trade_date, target_trade_date = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        _resolve_admin_target_trade_date(requested_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    target_us_trade_date = ( # 设置 target_us_trade_date，保存后续处理需要使用的值。
        current_us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if target_trade_date == latest_expected_trade_date  # 判断 target_trade_date == latest_expected_trade_date，决定是否进入这个处理分支。
        else _previous_weekday(target_trade_date)  # 处理上一个条件不成立时的备用逻辑。
    )
    row, payload = _load_snapshot(target_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    snapshot_present = row is not None and payload is not None # 设置 snapshot_present，保存后续处理需要使用的值。
    stale_snapshot = False # 设置 stale_snapshot，保存后续处理需要使用的值。

    if snapshot_present and payload is not None and row is not None:  # 判断 snapshot_present and payload is not None and row is not None，决定是否进入这个处理分支。
        if target_trade_date == latest_expected_trade_date and not _snapshot_matches_cycle(  # 判断 target_trade_date == latest_expected_trade_date and not _snapshot_matches_cycle(，决定是否进入这个处理分支。
            payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            us_trade_date=target_us_trade_date, # 设置 us_trade_date，保存后续处理需要使用的值。
        ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
            stale_snapshot = True # 设置 stale_snapshot，保存后续处理需要使用的值。
            effective_payload = _build_blank_admin_payload( # 设置 effective_payload，保存后续处理需要使用的值。
                now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
                target_trade_date=target_trade_date, # 设置 target_trade_date，保存后续处理需要使用的值。
                latest_expected_trade_date=latest_expected_trade_date, # 设置 latest_expected_trade_date，保存后续处理需要使用的值。
                target_us_trade_date=target_us_trade_date, # 设置 target_us_trade_date，保存后续处理需要使用的值。
            )
            effective_finalized = False # 设置 effective_finalized，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            effective_payload = payload # 设置 effective_payload，保存后续处理需要使用的值。
            effective_finalized = bool(row.finalized) # 设置 effective_finalized，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        effective_payload = _build_blank_admin_payload( # 设置 effective_payload，保存后续处理需要使用的值。
            now_bj=now_bj, # 设置 now_bj，保存后续处理需要使用的值。
            target_trade_date=target_trade_date, # 设置 target_trade_date，保存后续处理需要使用的值。
            latest_expected_trade_date=latest_expected_trade_date, # 设置 latest_expected_trade_date，保存后续处理需要使用的值。
            target_us_trade_date=target_us_trade_date, # 设置 target_us_trade_date，保存后续处理需要使用的值。
        )
        effective_finalized = False # 设置 effective_finalized，保存后续处理需要使用的值。

    normalized = _normalize_payload( # 设置 normalized，保存后续处理需要使用的值。
        target_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        effective_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        finalized=effective_finalized, # 设置 finalized，保存后续处理需要使用的值。
    )
    missing_sections = list(normalized.get("missing_sections") or []) # 设置 missing_sections，保存后续处理需要使用的值。
    integrity = _inspect_analysis_integrity(target_trade_date, normalized) # 设置 integrity，保存后续处理需要使用的值。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "target_trade_date": target_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "latest_expected_trade_date": latest_expected_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "us_trade_date": target_us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "snapshot_present": snapshot_present, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "stale_snapshot": stale_snapshot, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "finalized": bool(normalized.get("finalized")), # 调用这行代码对应的处理能力，推进当前业务流程。
        "complete": bool(normalized.get("finalized")) and not missing_sections, # 调用这行代码对应的处理能力，推进当前业务流程。
        "archive_state": str(normalized.get("archive_state") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "missing_sections": missing_sections, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "missing_section_count": len(missing_sections), # 调用这行代码对应的处理能力，推进当前业务流程。
        "as_of": str(normalized.get("as_of") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "updated_at": str(row.updated_at or "") if row is not None else "", # 调用这行代码对应的处理能力，推进当前业务流程。
        "final_sync_at": str(normalized.get("final_sync_at") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        "analysis_trigger": str(normalized.get("analysis_trigger") or ""), # 调用这行代码对应的处理能力，推进当前业务流程。
        **integrity,
    }


async def manual_refresh_external_wind(*, requested_date: str | None = None) -> dict[str, Any]:  # 定义 manual_refresh_external_wind 函数，把这段可复用处理逻辑集中封装。
    now_bj, current_us_trade_date, latest_expected_trade_date, target_trade_date = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        _resolve_admin_target_trade_date(requested_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    target_us_trade_date = ( # 设置 target_us_trade_date，保存后续处理需要使用的值。
        current_us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if target_trade_date == latest_expected_trade_date  # 判断 target_trade_date == latest_expected_trade_date，决定是否进入这个处理分支。
        else _previous_weekday(target_trade_date)  # 处理上一个条件不成立时的备用逻辑。
    )
    row, payload = _load_snapshot(target_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    previous_payload: dict[str, Any] | None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if row is None or payload is None:  # 判断 row is None or payload is None，决定是否进入这个处理分支。
        previous_payload = None # 设置 previous_payload，保存后续处理需要使用的值。
    elif target_trade_date == latest_expected_trade_date and not _snapshot_matches_cycle(  # 判断 target_trade_date == latest_expected_trade_date and not _snapshot_matches_cycle(，决定是否进入这个处理分支。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date=target_us_trade_date, # 设置 us_trade_date，保存后续处理需要使用的值。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        previous_payload = None # 设置 previous_payload，保存后续处理需要使用的值。
    else:  # 处理上一个条件不成立时的备用逻辑。
        previous_payload = payload # 设置 previous_payload，保存后续处理需要使用的值。

    base_payload = await _collect_base_payload( # 设置 base_payload，保存后续处理需要使用的值。
        target_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        target_us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        previous_payload=previous_payload, # 设置 previous_payload，保存后续处理需要使用的值。
    )
    missing_sections = _payload_missing_sections(base_payload) # 设置 missing_sections，保存后续处理需要使用的值。
    base_payload["archive_state"] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ARCHIVE_STATE_READY if not missing_sections else ARCHIVE_STATE_READY_FORCED # 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    base_payload["analysis_trigger"] = ANALYSIS_TRIGGER_MANUAL # 执行当前语句，完成该位置对应的数据处理或流程控制。
    await asyncio.to_thread(_save_snapshot, target_trade_date, base_payload, False)  # 等待异步任务完成，再继续执行后面的逻辑。
    await _run_analysis_once(  # 等待异步任务完成，再继续执行后面的逻辑。
        target_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        target_us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        base_payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        analysis_trigger=ANALYSIS_TRIGGER_MANUAL, # 设置 analysis_trigger，保存后续处理需要使用的值。
    )
    return await inspect_external_wind_status(requested_date=target_trade_date)  # 返回当前函数的处理结果或页面要渲染的结构。


async def manual_run_external_wind_analysis(*, requested_date: str | None = None) -> dict[str, Any]:  # 定义 manual_run_external_wind_analysis 函数，把这段可复用处理逻辑集中封装。
    now_bj, current_us_trade_date, latest_expected_trade_date, target_trade_date = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
        _resolve_admin_target_trade_date(requested_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    _ = now_bj # 设置 _，保存后续处理需要使用的值。
    target_us_trade_date = ( # 设置 target_us_trade_date，保存后续处理需要使用的值。
        current_us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
        if target_trade_date == latest_expected_trade_date  # 判断 target_trade_date == latest_expected_trade_date，决定是否进入这个处理分支。
        else _previous_weekday(target_trade_date)  # 处理上一个条件不成立时的备用逻辑。
    )
    row, payload = _load_snapshot(target_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    if row is None or payload is None:  # 判断 row is None or payload is None，决定是否进入这个处理分支。
        raise ValueError("请先完成外围风向补采，再手动触发收盘映射报告与催化补充")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    if target_trade_date == latest_expected_trade_date and not _snapshot_matches_cycle(  # 判断 target_trade_date == latest_expected_trade_date and not _snapshot_matches_cycle(，决定是否进入这个处理分支。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        us_trade_date=target_us_trade_date, # 设置 us_trade_date，保存后续处理需要使用的值。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        raise ValueError("当前外围风向快照已过期，请先执行手动补采并生成归档")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    await _run_analysis_once(  # 等待异步任务完成，再继续执行后面的逻辑。
        target_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        target_us_trade_date, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        analysis_trigger=ANALYSIS_TRIGGER_MANUAL, # 设置 analysis_trigger，保存后续处理需要使用的值。
    )
    return await inspect_external_wind_status(requested_date=target_trade_date)  # 返回当前函数的处理结果或页面要渲染的结构。


async def get_external_wind(*, requested_date: str | None = None) -> dict[str, Any]:  # 定义 get_external_wind 函数，把这段可复用处理逻辑集中封装。
    explicit_trade_date = _explicit_trade_date(requested_date) # 设置 explicit_trade_date，保存后续处理需要使用的值。
    now_bj = _now_bj() # 设置 now_bj，保存后续处理需要使用的值。
    current_us_trade_date = _latest_closed_us_trade_date(now_bj) # 设置 current_us_trade_date，保存后续处理需要使用的值。
    latest_expected_trade_date = _strict_next_trade_day(current_us_trade_date) # 设置 latest_expected_trade_date，保存后续处理需要使用的值。

    if explicit_trade_date:  # 判断 explicit_trade_date，决定是否进入这个处理分支。
        row, payload = _load_snapshot(explicit_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
        if payload is not None and row is not None:  # 判断 payload is not None and row is not None，决定是否进入这个处理分支。
            if explicit_trade_date == latest_expected_trade_date and not _snapshot_matches_cycle(  # 判断 explicit_trade_date == latest_expected_trade_date and not _snapshot_matches_cycle(，决定是否进入这个处理分支。
                payload, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                us_trade_date=current_us_trade_date, # 设置 us_trade_date，保存后续处理需要使用的值。
            ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
                blank = _blank_payload(explicit_trade_date) # 设置 blank，保存后续处理需要使用的值。
                blank["us_close_report_us_trade_date"] = current_us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
                blank["a_share_focus_date"] = _strict_prev_trade_day(explicit_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
                blank["archive_state"] = _blank_archive_state( # 调用这行代码对应的处理能力，推进当前业务流程。
                    now_bj, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    start_at=_collection_start_at(current_us_trade_date), # 设置 start_at，保存后续处理需要使用的值。
                    deadline_at=_analysis_deadline_at(explicit_trade_date), # 设置 deadline_at，保存后续处理需要使用的值。
                )
                return _to_response(explicit_trade_date, blank, finalized=False)  # 返回当前函数的处理结果或页面要渲染的结构。
            return _to_response(explicit_trade_date, payload, finalized=bool(row.finalized))  # 返回当前函数的处理结果或页面要渲染的结构。
        blank = _blank_payload(explicit_trade_date) # 设置 blank，保存后续处理需要使用的值。
        blank["archive_state"] = ARCHIVE_STATE_PENDING # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return _to_response(explicit_trade_date, blank, finalized=False)  # 返回当前函数的处理结果或页面要渲染的结构。

    target_trade_date = latest_expected_trade_date # 设置 target_trade_date，保存后续处理需要使用的值。
    row, payload = _load_snapshot(target_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    if (  # 判断 (，决定是否进入这个处理分支。
        payload is not None # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and row is not None # 执行当前语句，完成该位置对应的数据处理或流程控制。
        and _snapshot_matches_cycle(payload, us_trade_date=current_us_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    ): # 执行当前语句，完成该位置对应的数据处理或流程控制。
        return _to_response(target_trade_date, payload, finalized=bool(row.finalized))  # 返回当前函数的处理结果或页面要渲染的结构。
    blank = _blank_payload(target_trade_date) # 设置 blank，保存后续处理需要使用的值。
    blank["us_close_report_us_trade_date"] = current_us_trade_date # 执行当前语句，完成该位置对应的数据处理或流程控制。
    blank["a_share_focus_date"] = _strict_prev_trade_day(target_trade_date) # 调用这行代码对应的处理能力，推进当前业务流程。
    blank["archive_state"] = _blank_archive_state( # 调用这行代码对应的处理能力，推进当前业务流程。
        now_bj, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        start_at=_collection_start_at(current_us_trade_date), # 设置 start_at，保存后续处理需要使用的值。
        deadline_at=_analysis_deadline_at(target_trade_date), # 设置 deadline_at，保存后续处理需要使用的值。
    )
    return _to_response(target_trade_date, blank, finalized=False)  # 返回当前函数的处理结果或页面要渲染的结构。


async def external_wind_sync_loop() -> None:  # 定义 external_wind_sync_loop 函数，把这段可复用处理逻辑集中封装。
    while True:  # 在条件成立期间持续执行循环处理。
        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            await asyncio.sleep(await _process_external_archive_cycle(_now_bj()))  # 等待异步任务完成，再继续执行后面的逻辑。
        except asyncio.CancelledError:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.info("external wind sync loop cancelled")  # 记录运行日志，用于观察流程状态和排查问题。
            break # 执行当前语句，完成该位置对应的数据处理或流程控制。
        except Exception as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            logger.error("external wind sync loop error: %s", exc, exc_info=True)  # 记录运行日志，用于观察流程状态和排查问题。
            await asyncio.sleep(EXTERNAL_IDLE_INTERVAL_SECONDS)  # 等待异步任务完成，再继续执行后面的逻辑。
