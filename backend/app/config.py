"""
文件说明：后端配置中心。
作用：读取环境变量并集中管理数据库路径、接口密钥、缓存时间和后台任务开关。
"""

import logging  # 导入依赖模块或业务对象，供后续代码使用。
import os  # 导入依赖模块或业务对象，供后续代码使用。
from logging.handlers import RotatingFileHandler  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
from urllib.parse import urlparse  # 导入依赖模块或业务对象，供后续代码使用。

from dotenv import load_dotenv, set_key  # 导入依赖模块或业务对象，供后续代码使用。

# Load backend/.env first; fallback to backend/.env.example for local bootstrap.
_env_path = Path(__file__).resolve().parent.parent / ".env" # 设置 _env_path，保存后续处理需要使用的值。
if _env_path.exists():  # 判断 _env_path.exists()，决定是否进入这个处理分支。
    load_dotenv(_env_path) # 调用这行代码对应的处理能力，推进当前业务流程。
else:  # 处理上一个条件不成立时的备用逻辑。
    _example_path = Path(__file__).resolve().parent.parent / ".env.example" # 设置 _example_path，保存后续处理需要使用的值。
    if _example_path.exists():  # 判断 _example_path.exists()，决定是否进入这个处理分支。
        load_dotenv(_example_path) # 调用这行代码对应的处理能力，推进当前业务流程。


BASE_DIR = Path(__file__).resolve().parent.parent # 设置 BASE_DIR，保存后续处理需要使用的值。


def _as_bool(value: str, default: bool = False) -> bool:  # 定义 _as_bool 函数，把这段可复用处理逻辑集中封装。
    norm = (value or "").strip().lower() # 设置 norm，保存后续处理需要使用的值。
    if norm in {"1", "true", "yes", "on"}:  # 判断 norm in {"1", "true", "yes", "on"}，决定是否进入这个处理分支。
        return True  # 返回当前函数的处理结果或页面要渲染的结构。
    if norm in {"0", "false", "no", "off"}:  # 判断 norm in {"0", "false", "no", "off"}，决定是否进入这个处理分支。
        return False  # 返回当前函数的处理结果或页面要渲染的结构。
    return default  # 返回当前函数的处理结果或页面要渲染的结构。


def _as_int(  # 定义 _as_int 函数，把这段可复用处理逻辑集中封装。
    value: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    default: int, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    *,
    min_value: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    max_value: int | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> int: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        parsed = int(str(value).strip()) # 设置 parsed，保存后续处理需要使用的值。
    except (TypeError, ValueError):  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    if min_value is not None and parsed < min_value:  # 判断 min_value is not None and parsed < min_value，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    if max_value is not None and parsed > max_value:  # 判断 max_value is not None and parsed > max_value，决定是否进入这个处理分支。
        return default  # 返回当前函数的处理结果或页面要渲染的结构。
    return parsed  # 返回当前函数的处理结果或页面要渲染的结构。


def _parse_csv(value: str) -> tuple[str, ...]:  # 定义 _parse_csv 函数，把这段可复用处理逻辑集中封装。
    return tuple(item.strip() for item in (value or "").split(",") if item.strip())  # 返回当前函数的处理结果或页面要渲染的结构。


DEFAULT_NEWSNOW_STOCK_SOURCE_WHITELIST: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cls-telegraph", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cls-depth", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "cls-hot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "wallstreetcn-quick", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "wallstreetcn-hot", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "wallstreetcn-news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "mktnews-flash", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "jin10", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "xueqiu-hotstock", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "gelonghui", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "fastbull-express", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "fastbull-news", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
DEFAULT_NEWSNOW_ALLOWED_HOSTS: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "newsnow.busiyi.world", # 执行当前语句，完成该位置对应的数据处理或流程控制。
)


def _normalize_host(value: str) -> str:  # 定义 _normalize_host 函数，把这段可复用处理逻辑集中封装。
    text = (value or "").strip().lower() # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return ""  # 返回当前函数的处理结果或页面要渲染的结构。
    if "://" in text:  # 判断 "://" in text，决定是否进入这个处理分支。
        return (urlparse(text).hostname or "").strip().lower()  # 返回当前函数的处理结果或页面要渲染的结构。
    if text.startswith("[") and "]" in text:  # 判断 text.startswith("[") and "]" in text，决定是否进入这个处理分支。
        return text[1:text.index("]")].strip().lower()  # 返回当前函数的处理结果或页面要渲染的结构。
    if text.count(":") == 1:  # 判断 text.count(":") == 1，决定是否进入这个处理分支。
        return text.split(":", 1)[0].strip().lower()  # 返回当前函数的处理结果或页面要渲染的结构。
    return text  # 返回当前函数的处理结果或页面要渲染的结构。


def _extract_hostname(url: str) -> str:  # 定义 _extract_hostname 函数，把这段可复用处理逻辑集中封装。
    return (urlparse((url or "").strip()).hostname or "").strip().lower()  # 返回当前函数的处理结果或页面要渲染的结构。


_db_path = os.getenv("DB_PATH", "./data/app.db") # 设置 _db_path，保存后续处理需要使用的值。
_db_path_obj = Path(_db_path) # 设置 _db_path_obj，保存后续处理需要使用的值。
DB_PATH: str = str( # 调用这行代码对应的处理能力，推进当前业务流程。
    (_db_path_obj if _db_path_obj.is_absolute() else (BASE_DIR / _db_path_obj)).resolve() # 调用这行代码对应的处理能力，推进当前业务流程。
)
ADMIN_TOKEN: str = os.getenv("ADMIN_TOKEN", "") # 调用这行代码对应的处理能力，推进当前业务流程。
ADMIN_AUTH_MODE: str = os.getenv("ADMIN_AUTH_MODE", "dual").strip().lower() or "dual" # 调用这行代码对应的处理能力，推进当前业务流程。
ADMIN_ENFORCE_IP: bool = _as_bool(os.getenv("ADMIN_ENFORCE_IP", "false"), default=False) # 调用这行代码对应的处理能力，推进当前业务流程。
CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:5173") # 调用这行代码对应的处理能力，推进当前业务流程。
SYNC_HOUR: int = _as_int(os.getenv("SYNC_HOUR", "17"), 17, min_value=0, max_value=23) # 调用这行代码对应的处理能力，推进当前业务流程。
SYNC_MINUTE: int = _as_int(os.getenv("SYNC_MINUTE", "5"), 5, min_value=0, max_value=59) # 调用这行代码对应的处理能力，推进当前业务流程。
SYNC_RETRY_INTERVAL_MINUTES: int = _as_int( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("SYNC_RETRY_INTERVAL_MINUTES", "30"), # 调用这行代码对应的处理能力，推进当前业务流程。
    30, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    min_value=1, # 设置 min_value，保存后续处理需要使用的值。
    max_value=180, # 设置 max_value，保存后续处理需要使用的值。
)
NEWSNOW_BASE_URL: str = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    os.getenv("NEWSNOW_BASE_URL", "https://newsnow.busiyi.world").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
    or "https://newsnow.busiyi.world" # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
_configured_newsnow_host = _extract_hostname(NEWSNOW_BASE_URL) # 设置 _configured_newsnow_host，保存后续处理需要使用的值。
_newsnow_allowed_hosts = list(DEFAULT_NEWSNOW_ALLOWED_HOSTS) + list( # 设置 _newsnow_allowed_hosts，保存后续处理需要使用的值。
    _parse_csv(os.getenv("NEWSNOW_ALLOWED_HOSTS", "")) # 调用这行代码对应的处理能力，推进当前业务流程。
)
if _configured_newsnow_host:  # 判断 _configured_newsnow_host，决定是否进入这个处理分支。
    _newsnow_allowed_hosts.append(_configured_newsnow_host) # 调用这行代码对应的处理能力，推进当前业务流程。
NEWSNOW_ALLOWED_HOSTS: tuple[str, ...] = tuple( # 调用这行代码对应的处理能力，推进当前业务流程。
    item # 执行当前语句，完成该位置对应的数据处理或流程控制。
    for item in dict.fromkeys(_normalize_host(host) for host in _newsnow_allowed_hosts)  # 遍历数据集合，逐项执行同一套处理逻辑。
    if item  # 判断 item，决定是否进入这个处理分支。
)
NEWSNOW_HOME_SOURCE_ID: str = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    os.getenv("NEWSNOW_HOME_SOURCE_ID", "cls-telegraph").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
)
NEWSNOW_SOURCE_WHITELIST: tuple[str, ...] = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _parse_csv(os.getenv("NEWSNOW_SOURCE_WHITELIST", "")) # 调用这行代码对应的处理能力，推进当前业务流程。
    or DEFAULT_NEWSNOW_STOCK_SOURCE_WHITELIST # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
ENABLE_CONCEPT_ENRICHMENT: bool = _as_bool( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("ENABLE_CONCEPT_ENRICHMENT", "true"), # 调用这行代码对应的处理能力，推进当前业务流程。
    default=True, # 设置 default，保存后续处理需要使用的值。
)
ENABLE_CHART_SNAPSHOT_SYNC: bool = _as_bool( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("ENABLE_CHART_SNAPSHOT_SYNC", "true"), # 调用这行代码对应的处理能力，推进当前业务流程。
    default=True, # 设置 default，保存后续处理需要使用的值。
)
ENABLE_DABANKE_ENRICH_SYNC: bool = _as_bool( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("ENABLE_DABANKE_ENRICH_SYNC", "true"), # 调用这行代码对应的处理能力，推进当前业务流程。
    default=True, # 设置 default，保存后续处理需要使用的值。
)
DABANKE_COOKIE_HEADER: str = os.getenv("DABANKE_COOKIE_HEADER", "").strip() # 调用这行代码对应的处理能力，推进当前业务流程。
ENABLE_INTRADAY_SYNC: bool = _as_bool( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("ENABLE_INTRADAY_SYNC", "true"), # 调用这行代码对应的处理能力，推进当前业务流程。
    default=True, # 设置 default，保存后续处理需要使用的值。
)
ENABLE_BACKGROUND_JOBS: bool = _as_bool( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("ENABLE_BACKGROUND_JOBS", "true"), # 调用这行代码对应的处理能力，推进当前业务流程。
    default=True, # 设置 default，保存后续处理需要使用的值。
)
ENABLE_JIUYAN_ACTION_SYNC: bool = _as_bool( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("ENABLE_JIUYAN_ACTION_SYNC", os.getenv("ENABLE_JIUYANG_ACTION_SYNC", "true")), # 调用这行代码对应的处理能力，推进当前业务流程。
    default=True, # 设置 default，保存后续处理需要使用的值。
)
JIUYAN_ACTION_STORAGE_STATE_PATH: str = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    os.getenv( # 调用这行代码对应的处理能力，推进当前业务流程。
        "JIUYAN_ACTION_STORAGE_STATE_PATH", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        os.getenv("JIUYANG_ACTION_STORAGE_STATE_PATH", ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    ).strip() # 调用这行代码对应的处理能力，推进当前业务流程。
)
JIUYAN_ACTION_COOKIE_HEADER: str = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    os.getenv( # 调用这行代码对应的处理能力，推进当前业务流程。
        "JIUYAN_ACTION_COOKIE_HEADER", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        os.getenv("JIUYANG_ACTION_COOKIE_HEADER", ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    ).strip() # 调用这行代码对应的处理能力，推进当前业务流程。
)
JIUYAN_ACTION_SESSION_TOKEN: str = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    os.getenv( # 调用这行代码对应的处理能力，推进当前业务流程。
        "JIUYAN_ACTION_SESSION_TOKEN", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        os.getenv("JIUYANG_ACTION_SESSION_TOKEN", ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    ).strip() # 调用这行代码对应的处理能力，推进当前业务流程。
)
JIUYAN_ACTION_COOKIE_DOMAIN: str = ( # 执行当前语句，完成该位置对应的数据处理或流程控制。
    os.getenv( # 调用这行代码对应的处理能力，推进当前业务流程。
        "JIUYAN_ACTION_COOKIE_DOMAIN", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        os.getenv("JIUYANG_ACTION_COOKIE_DOMAIN", ""), # 调用这行代码对应的处理能力，推进当前业务流程。
    ).strip() # 调用这行代码对应的处理能力，推进当前业务流程。
)
JIUYAN_ACTION_API_SIGNING_SECRET: str = (
    os.getenv(
        "JIUYAN_ACTION_API_SIGNING_SECRET",
        os.getenv("JIUYANG_ACTION_API_SIGNING_SECRET", ""),
    ).strip()
)

# Backward-compatible aliases during the jiuyang -> jiuyan rename.
ENABLE_JIUYANG_ACTION_SYNC = ENABLE_JIUYAN_ACTION_SYNC # 设置 ENABLE_JIUYANG_ACTION_SYNC，保存后续处理需要使用的值。
JIUYANG_ACTION_STORAGE_STATE_PATH = JIUYAN_ACTION_STORAGE_STATE_PATH # 设置 JIUYANG_ACTION_STORAGE_STATE_PATH，保存后续处理需要使用的值。
JIUYANG_ACTION_COOKIE_HEADER = JIUYAN_ACTION_COOKIE_HEADER # 设置 JIUYANG_ACTION_COOKIE_HEADER，保存后续处理需要使用的值。
JIUYANG_ACTION_SESSION_TOKEN = JIUYAN_ACTION_SESSION_TOKEN # 设置 JIUYANG_ACTION_SESSION_TOKEN，保存后续处理需要使用的值。
JIUYANG_ACTION_COOKIE_DOMAIN = JIUYAN_ACTION_COOKIE_DOMAIN # 设置 JIUYANG_ACTION_COOKIE_DOMAIN，保存后续处理需要使用的值。
JIUYANG_ACTION_API_SIGNING_SECRET = JIUYAN_ACTION_API_SIGNING_SECRET
INTRADAY_SYNC_INTERVAL_SECONDS: int = _as_int( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("INTRADAY_SYNC_INTERVAL_SECONDS", "300"), # 调用这行代码对应的处理能力，推进当前业务流程。
    300, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    min_value=30, # 设置 min_value，保存后续处理需要使用的值。
    max_value=1800, # 设置 max_value，保存后续处理需要使用的值。
)
INTRADAY_CACHE_TTL_SECONDS: int = _as_int( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("INTRADAY_CACHE_TTL_SECONDS", "180"), # 调用这行代码对应的处理能力，推进当前业务流程。
    180, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    min_value=30, # 设置 min_value，保存后续处理需要使用的值。
    max_value=3600, # 设置 max_value，保存后续处理需要使用的值。
)
INTRADAY_CANDIDATE_LIMIT: int = _as_int( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("INTRADAY_CANDIDATE_LIMIT", "30"), # 调用这行代码对应的处理能力，推进当前业务流程。
    30, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    min_value=5, # 设置 min_value，保存后续处理需要使用的值。
    max_value=120, # 设置 max_value，保存后续处理需要使用的值。
)
INTRADAY_AUCTION_SYMBOL_LIMIT: int = _as_int( # 调用这行代码对应的处理能力，推进当前业务流程。
    os.getenv("INTRADAY_AUCTION_SYMBOL_LIMIT", "12"), # 调用这行代码对应的处理能力，推进当前业务流程。
    12, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    min_value=0, # 设置 min_value，保存后续处理需要使用的值。
    max_value=60, # 设置 max_value，保存后续处理需要使用的值。
)
DATA_RETENTION_DAYS: int = int(os.getenv("DATA_RETENTION_DAYS", "0")) # 调用这行代码对应的处理能力，推进当前业务流程。


def _normalize_whitelist(values: list[str] | tuple[str, ...]) -> tuple[str, ...]:  # 定义 _normalize_whitelist 函数，把这段可复用处理逻辑集中封装。
    result: list[str] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    seen: set[str] = set() # 调用这行代码对应的处理能力，推进当前业务流程。
    for value in values:  # 遍历数据集合，逐项执行同一套处理逻辑。
        item = value.strip() # 设置 item，保存后续处理需要使用的值。
        if not item or item in seen:  # 判断 not item or item in seen，决定是否进入这个处理分支。
            continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
        seen.add(item) # 调用这行代码对应的处理能力，推进当前业务流程。
        result.append(item) # 调用这行代码对应的处理能力，推进当前业务流程。
    return tuple(result)  # 返回当前函数的处理结果或页面要渲染的结构。


def _validate_newsnow_base_url(base_url: str) -> str:  # 定义 _validate_newsnow_base_url 函数，把这段可复用处理逻辑集中封装。
    normalized = (base_url or "").strip() # 设置 normalized，保存后续处理需要使用的值。
    parsed = urlparse(normalized) # 设置 parsed，保存后续处理需要使用的值。

    if parsed.scheme not in {"http", "https"}:  # 判断 parsed.scheme not in {"http", "https"}，决定是否进入这个处理分支。
        raise ValueError("baseUrl must start with http:// or https://")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    if not parsed.hostname:  # 判断 not parsed.hostname，决定是否进入这个处理分支。
        raise ValueError("baseUrl must include a valid host")  # 主动抛出异常，中止当前流程并把错误交给上层处理。
    if parsed.path not in {"", "/"} or parsed.params or parsed.query or parsed.fragment:  # 判断 parsed.path not in {"", "/"} or parsed.params or parsed.query or parsed.fragment，决定是否进入这个处理分支。
        raise ValueError("baseUrl must be a plain origin without path/query/fragment")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    host = parsed.hostname.strip().lower() # 设置 host，保存后续处理需要使用的值。
    if host not in NEWSNOW_ALLOWED_HOSTS:  # 判断 host not in NEWSNOW_ALLOWED_HOSTS，决定是否进入这个处理分支。
        raise ValueError(  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            f"baseUrl host '{host}' is not allowed; update NEWSNOW_ALLOWED_HOSTS in backend/.env if needed" # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
    return normalized.rstrip("/")  # 返回当前函数的处理结果或页面要渲染的结构。


def get_newsnow_settings() -> dict:  # 定义 get_newsnow_settings 函数，把这段可复用处理逻辑集中封装。
    return {  # 返回当前函数的处理结果或页面要渲染的结构。
        "base_url": NEWSNOW_BASE_URL, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "home_source_id": NEWSNOW_HOME_SOURCE_ID, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "source_whitelist": list(NEWSNOW_SOURCE_WHITELIST), # 调用这行代码对应的处理能力，推进当前业务流程。
    }


def update_newsnow_settings(  # 定义 update_newsnow_settings 函数，把这段可复用处理逻辑集中封装。
    *,
    base_url: str | None = None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    home_source_id: str, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    source_whitelist: list[str] | tuple[str, ...], # 执行当前语句，完成该位置对应的数据处理或流程控制。
    persist: bool = True, # 执行当前语句，完成该位置对应的数据处理或流程控制。
) -> dict: # 执行当前语句，完成该位置对应的数据处理或流程控制。
    global NEWSNOW_BASE_URL, NEWSNOW_HOME_SOURCE_ID, NEWSNOW_SOURCE_WHITELIST # 执行当前语句，完成该位置对应的数据处理或流程控制。

    normalized_base_url = ( # 设置 normalized_base_url，保存后续处理需要使用的值。
        NEWSNOW_BASE_URL if base_url is None else (base_url.strip() or NEWSNOW_BASE_URL) # 调用这行代码对应的处理能力，推进当前业务流程。
    )
    normalized_base_url = _validate_newsnow_base_url(normalized_base_url) # 设置 normalized_base_url，保存后续处理需要使用的值。
    normalized_home = home_source_id.strip() # 设置 normalized_home，保存后续处理需要使用的值。
    normalized_whitelist = list(_normalize_whitelist(source_whitelist)) # 设置 normalized_whitelist，保存后续处理需要使用的值。

    if normalized_whitelist and normalized_home and normalized_home not in normalized_whitelist:  # 判断 normalized_whitelist and normalized_home and normalized_home not in normalized_whitelist，决定是否进入这个处理分支。
        normalized_whitelist.insert(0, normalized_home) # 调用这行代码对应的处理能力，推进当前业务流程。

    NEWSNOW_BASE_URL = normalized_base_url # 设置 NEWSNOW_BASE_URL，保存后续处理需要使用的值。
    NEWSNOW_HOME_SOURCE_ID = normalized_home # 设置 NEWSNOW_HOME_SOURCE_ID，保存后续处理需要使用的值。
    NEWSNOW_SOURCE_WHITELIST = tuple(normalized_whitelist) # 设置 NEWSNOW_SOURCE_WHITELIST，保存后续处理需要使用的值。

    if persist:  # 判断 persist，决定是否进入这个处理分支。
        env_path = BASE_DIR / ".env" # 设置 env_path，保存后续处理需要使用的值。
        if not env_path.exists():  # 判断 not env_path.exists()，决定是否进入这个处理分支。
            env_path.touch() # 调用这行代码对应的处理能力，推进当前业务流程。
        set_key(str(env_path), "NEWSNOW_BASE_URL", NEWSNOW_BASE_URL, quote_mode="never") # 调用这行代码对应的处理能力，推进当前业务流程。
        set_key(str(env_path), "NEWSNOW_HOME_SOURCE_ID", NEWSNOW_HOME_SOURCE_ID, quote_mode="never") # 调用这行代码对应的处理能力，推进当前业务流程。
        set_key( # 调用这行代码对应的处理能力，推进当前业务流程。
            str(env_path), # 调用这行代码对应的处理能力，推进当前业务流程。
            "NEWSNOW_SOURCE_WHITELIST", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            ",".join(NEWSNOW_SOURCE_WHITELIST), # 调用这行代码对应的处理能力，推进当前业务流程。
            quote_mode="never", # 设置 quote_mode，保存后续处理需要使用的值。
        )

    return get_newsnow_settings()  # 返回当前函数的处理结果或页面要渲染的结构。


def setup_logging() -> None:  # 定义 setup_logging 函数，把这段可复用处理逻辑集中封装。
    """Initialize root logger with console and rotating file handlers."""
    logger = logging.getLogger() # 设置 logger，保存后续处理需要使用的值。
    logger.setLevel(logging.INFO)  # 记录运行日志，用于观察流程状态和排查问题。

    if getattr(setup_logging, "_initialized", False):  # 判断 getattr(setup_logging, "_initialized", False)，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。
    setup_logging._initialized = True # 执行当前语句，完成该位置对应的数据处理或流程控制。

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s") # 设置 formatter，保存后续处理需要使用的值。

    # Remove old handlers with the same names to avoid duplicate logs on reload.
    for handler in list(logger.handlers):  # 遍历数据集合，逐项执行同一套处理逻辑。
        if handler.get_name() in {"a3_console", "a3_file"}:  # 判断 handler.get_name() in {"a3_console", "a3_file"}，决定是否进入这个处理分支。
            logger.removeHandler(handler)  # 记录运行日志，用于观察流程状态和排查问题。
            try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
                handler.close() # 调用这行代码对应的处理能力，推进当前业务流程。
            except Exception:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
                pass # 执行当前语句，完成该位置对应的数据处理或流程控制。

    console_handler = logging.StreamHandler() # 设置 console_handler，保存后续处理需要使用的值。
    console_handler.set_name("a3_console") # 调用这行代码对应的处理能力，推进当前业务流程。
    console_handler.setFormatter(formatter) # 调用这行代码对应的处理能力，推进当前业务流程。
    logger.addHandler(console_handler)  # 记录运行日志，用于观察流程状态和排查问题。

    log_dir = BASE_DIR / "data" # 设置 log_dir，保存后续处理需要使用的值。
    log_dir.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。

    file_handler = RotatingFileHandler( # 设置 file_handler，保存后续处理需要使用的值。
        str(log_dir / "app.log"), # 调用这行代码对应的处理能力，推进当前业务流程。
        maxBytes=5 * 1024 * 1024, # 设置 maxBytes，保存后续处理需要使用的值。
        backupCount=3, # 设置 backupCount，保存后续处理需要使用的值。
        encoding="utf-8", # 设置 encoding，保存后续处理需要使用的值。
    )
    file_handler.set_name("a3_file") # 调用这行代码对应的处理能力，推进当前业务流程。
    file_handler.setFormatter(formatter) # 调用这行代码对应的处理能力，推进当前业务流程。
    logger.addHandler(file_handler)  # 记录运行日志，用于观察流程状态和排查问题。


def validate_runtime_config() -> None:  # 定义 validate_runtime_config 函数，把这段可复用处理逻辑集中封装。
    """Validate security-related runtime config before app startup."""
    admin_token = ADMIN_TOKEN.strip() # 设置 admin_token，保存后续处理需要使用的值。
    if not admin_token:  # 判断 not admin_token，决定是否进入这个处理分支。
        raise RuntimeError("ADMIN_TOKEN cannot be empty. Set it in backend/.env.")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    weak_tokens = { # 设置 weak_tokens，保存后续处理需要使用的值。
        "change_me_in_production", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "changeme", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "admin", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "default", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "123456", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    }
    if admin_token.lower() in weak_tokens:  # 判断 admin_token.lower() in weak_tokens，决定是否进入这个处理分支。
        raise RuntimeError(  # 主动抛出异常，中止当前流程并把错误交给上层处理。
            "ADMIN_TOKEN cannot use example/weak values. Set a strong random token in backend/.env." # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )

    if ADMIN_AUTH_MODE not in {"dual", "bearer"}:  # 判断 ADMIN_AUTH_MODE not in {"dual", "bearer"}，决定是否进入这个处理分支。
        raise RuntimeError("ADMIN_AUTH_MODE must be either 'dual' or 'bearer'.")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        _validate_newsnow_base_url(NEWSNOW_BASE_URL) # 调用这行代码对应的处理能力，推进当前业务流程。
    except ValueError as exc:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        raise RuntimeError(str(exc)) from exc  # 主动抛出异常，中止当前流程并把错误交给上层处理。
