"""
文件说明：FastAPI 后端主入口。
作用：负责创建应用、配置 CORS、注册路由、启动后台同步并统一处理异常。
"""

import time  # 导入依赖模块或业务对象，供后续代码使用。
import asyncio  # 导入依赖模块或业务对象，供后续代码使用。
import logging  # 导入依赖模块或业务对象，供后续代码使用。
from contextlib import asynccontextmanager  # 导入依赖模块或业务对象，供后续代码使用。

from fastapi import FastAPI, Request  # 导入依赖模块或业务对象，供后续代码使用。
from fastapi.responses import JSONResponse  # 导入依赖模块或业务对象，供后续代码使用。
from fastapi.exceptions import RequestValidationError  # 导入依赖模块或业务对象，供后续代码使用。
from fastapi.middleware.cors import CORSMiddleware  # 导入依赖模块或业务对象，供后续代码使用。
from starlette.exceptions import HTTPException as StarletteHTTPException  # 导入依赖模块或业务对象，供后续代码使用。
from sqlmodel import Session, SQLModel  # 导入依赖模块或业务对象，供后续代码使用。

from app import config as app_config  # 导入依赖模块或业务对象，供后续代码使用。
from app.config import setup_logging, CORS_ORIGINS, validate_runtime_config  # 导入依赖模块或业务对象，供后续代码使用。


# === 日志初始化 ===
setup_logging() # 调用这行代码对应的处理能力，推进当前业务流程。
logger = logging.getLogger("app") # 设置 logger，保存后续处理需要使用的值。


# === Lifespan ===
@asynccontextmanager # 给下面的函数或类添加框架约定的额外能力。
async def lifespan(app: FastAPI):  # 定义 lifespan 函数，把这段可复用处理逻辑集中封装。
    """应用启动 / 关闭生命周期"""
    logger.info("A股涨停复盘 API 启动")  # 记录运行日志，用于观察流程状态和排查问题。

    # 0. 启动前配置校验
    validate_runtime_config() # 调用这行代码对应的处理能力，推进当前业务流程。

    # 1. 确保数据库表齐全（含后续新增表，如 sync_log）
    from app.database import engine, migrate_legacy_jiuyan_action_tables  # 导入依赖模块或业务对象，供后续代码使用。
    from app.models import tables as _tables  # noqa: F401
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        migrate_legacy_jiuyan_action_tables() # 调用这行代码对应的处理能力，推进当前业务流程。
        SQLModel.metadata.create_all(engine) # 调用这行代码对应的处理能力，推进当前业务流程。
        logger.info("数据库表结构检查完成")  # 记录运行日志，用于观察流程状态和排查问题。
    except Exception as e:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning(f"数据库表结构检查失败: {e}")  # 记录运行日志，用于观察流程状态和排查问题。

    # 2. 加载交易日历到内存
    from app.utils.date_utils import load_trade_calendar  # 导入依赖模块或业务对象，供后续代码使用。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        with Session(engine) as session: # 打开上下文资源，并在代码块结束后自动清理。
            load_trade_calendar(session) # 调用这行代码对应的处理能力，推进当前业务流程。
        logger.info("交易日历已加载到内存")  # 记录运行日志，用于观察流程状态和排查问题。
    except Exception as e:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        logger.warning(f"交易日历加载失败（首次启动正常）: {e}")  # 记录运行日志，用于观察流程状态和排查问题。

    # 3. 启动后台任务：补采 + 定时同步
    tasks: list[asyncio.Task] = [] # 执行当前语句，完成该位置对应的数据处理或流程控制。
    if app_config.ENABLE_BACKGROUND_JOBS:  # 判断 app_config.ENABLE_BACKGROUND_JOBS，决定是否进入这个处理分支。
        from app.services.sync import (  # 导入依赖模块或业务对象，供后续代码使用。
            daily_sync_loop, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            intraday_sync_loop, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            startup_backfill, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        )
        from app.services.external_wind_archive import external_wind_sync_loop  # 导入依赖模块或业务对象，供后续代码使用。
        from app.services.newsnow import newsnow_cache_loop  # 导入依赖模块或业务对象，供后续代码使用。
        tasks = [ # 设置 tasks，保存后续处理需要使用的值。
            asyncio.create_task(startup_backfill()), # 调用这行代码对应的处理能力，推进当前业务流程。
            asyncio.create_task(daily_sync_loop()), # 调用这行代码对应的处理能力，推进当前业务流程。
            asyncio.create_task(intraday_sync_loop()), # 调用这行代码对应的处理能力，推进当前业务流程。
            asyncio.create_task(external_wind_sync_loop()), # 调用这行代码对应的处理能力，推进当前业务流程。
            asyncio.create_task(newsnow_cache_loop()), # 调用这行代码对应的处理能力，推进当前业务流程。
        ]
        logger.info("后台同步任务已启用，共 %s 个", len(tasks))  # 记录运行日志，用于观察流程状态和排查问题。
    else:  # 处理上一个条件不成立时的备用逻辑。
        logger.info("后台同步任务已禁用（ENABLE_BACKGROUND_JOBS=false）")  # 记录运行日志，用于观察流程状态和排查问题。

    yield # 执行当前语句，完成该位置对应的数据处理或流程控制。

    # 关闭时取消后台任务
    for task in tasks:  # 遍历数据集合，逐项执行同一套处理逻辑。
        task.cancel() # 调用这行代码对应的处理能力，推进当前业务流程。
    logger.info("A股涨停复盘 API 关闭")  # 记录运行日志，用于观察流程状态和排查问题。


# === FastAPI 应用 ===
app = FastAPI( # 设置 app，保存后续处理需要使用的值。
    title="A股涨停复盘 API", # 设置 title，保存后续处理需要使用的值。
    version="1.0.0", # 设置 version，保存后续处理需要使用的值。
    lifespan=lifespan, # 设置 lifespan，保存后续处理需要使用的值。
)


# === CORS 中间件 ===
app.add_middleware( # 调用这行代码对应的处理能力，推进当前业务流程。
    CORSMiddleware, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    allow_origins=CORS_ORIGINS.split(","), # 设置 allow_origins，保存后续处理需要使用的值。
    allow_credentials=True, # 设置 allow_credentials，保存后续处理需要使用的值。
    allow_methods=["*"], # 设置 allow_methods，保存后续处理需要使用的值。
    allow_headers=["*"], # 设置 allow_headers，保存后续处理需要使用的值。
)


# === Admin / 单用户受保护路由中间件 ===
LOCAL_CLIENT_HOSTS = {"127.0.0.1", "::1", "localhost"} # 设置 LOCAL_CLIENT_HOSTS，保存后续处理需要使用的值。
TOKEN_PROTECTED_PATHS = {"/api/system/newsnow-settings"} # 设置 TOKEN_PROTECTED_PATHS，保存后续处理需要使用的值。


def _extract_admin_token(request: Request) -> str:  # 定义 _extract_admin_token 函数，把这段可复用处理逻辑集中封装。
    auth_header = request.headers.get("Authorization", "") # 设置 auth_header，保存后续处理需要使用的值。
    if auth_header.lower().startswith("bearer "):  # 判断 auth_header.lower().startswith("bearer ")，决定是否进入这个处理分支。
        return auth_header[7:].strip()  # 返回当前函数的处理结果或页面要渲染的结构。
    return ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _get_client_ip(request: Request) -> str:  # 定义 _get_client_ip 函数，把这段可复用处理逻辑集中封装。
    return request.client.host if request.client else ""  # 返回当前函数的处理结果或页面要渲染的结构。


def _is_local_client(request: Request) -> bool:  # 定义 _is_local_client 函数，把这段可复用处理逻辑集中封装。
    return _get_client_ip(request) in LOCAL_CLIENT_HOSTS  # 返回当前函数的处理结果或页面要渲染的结构。


def _match_protected_scope(path: str) -> str | None:  # 定义 _match_protected_scope 函数，把这段可复用处理逻辑集中封装。
    if path.startswith("/api/admin"):  # 判断 path.startswith("/api/admin")，决定是否进入这个处理分支。
        return "admin"  # 返回当前函数的处理结果或页面要渲染的结构。
    if path.startswith("/api/user") or path in TOKEN_PROTECTED_PATHS:  # 判断 path.startswith("/api/user") or path in TOKEN_PROTECTED_PATHS，决定是否进入这个处理分支。
        return "single-user"  # 返回当前函数的处理结果或页面要渲染的结构。
    return None  # 返回当前函数的处理结果或页面要渲染的结构。


def _build_auth_error_response(status_code: int, message: str) -> JSONResponse:  # 定义 _build_auth_error_response 函数，把这段可复用处理逻辑集中封装。
    payload = { # 设置 payload，保存后续处理需要使用的值。
        "code": status_code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "data": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "message": message, # 执行当前语句，完成该位置对应的数据处理或流程控制。
        "timestamp": int(time.time() * 1000), # 调用这行代码对应的处理能力，推进当前业务流程。
    }
    headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None # 执行当前语句，完成该位置对应的数据处理或流程控制。
    return JSONResponse(status_code=status_code, headers=headers, content=payload)  # 返回当前函数的处理结果或页面要渲染的结构。


@app.middleware("http")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def admin_guard(request: Request, call_next):  # 定义 admin_guard 函数，把这段可复用处理逻辑集中封装。
    # Let CORS preflight requests pass through; browsers do not attach auth headers here.
    if request.method.upper() == "OPTIONS":  # 判断 request.method.upper() == "OPTIONS"，决定是否进入这个处理分支。
        return await call_next(request)  # 返回当前函数的处理结果或页面要渲染的结构。

    scope = _match_protected_scope(request.url.path) # 设置 scope，保存后续处理需要使用的值。
    if scope is not None:  # 判断 scope is not None，决定是否进入这个处理分支。
        legacy_token = request.headers.get("X-Admin-Token", "").strip() # 设置 legacy_token，保存后续处理需要使用的值。
        bearer_token = _extract_admin_token(request) # 设置 bearer_token，保存后续处理需要使用的值。

        if app_config.ADMIN_AUTH_MODE == "dual":  # 判断 app_config.ADMIN_AUTH_MODE == "dual"，决定是否进入这个处理分支。
            provided_token = bearer_token or legacy_token # 设置 provided_token，保存后续处理需要使用的值。
        else:  # 处理上一个条件不成立时的备用逻辑。
            provided_token = bearer_token # 设置 provided_token，保存后续处理需要使用的值。

        if provided_token != app_config.ADMIN_TOKEN:  # 判断 provided_token != app_config.ADMIN_TOKEN，决定是否进入这个处理分支。
            return _build_auth_error_response(401, "Unauthorized")  # 返回当前函数的处理结果或页面要渲染的结构。

        if scope == "admin" and app_config.ADMIN_ENFORCE_IP and not _is_local_client(request):  # 判断 scope == "admin" and app_config.ADMIN_ENFORCE_IP and not _is_local_client(request)，决定是否进入这个处理分支。
            return _build_auth_error_response(403, "Forbidden")  # 返回当前函数的处理结果或页面要渲染的结构。
    return await call_next(request)  # 返回当前函数的处理结果或页面要渲染的结构。


# === 全局异常处理器 ===

# 1. 参数验证错误 → 400
@app.exception_handler(RequestValidationError)  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def validation_handler(request: Request, exc: RequestValidationError):  # 定义 validation_handler 函数，把这段可复用处理逻辑集中封装。
    first_error = exc.errors()[0] if exc.errors() else {} # 设置 first_error，保存后续处理需要使用的值。
    return JSONResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        status_code=400, # 设置 status_code，保存后续处理需要使用的值。
        content={ # 设置 content，保存后续处理需要使用的值。
            "code": 400, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "data": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "message": f"参数错误: {first_error.get('msg', '未知')}", # 调用这行代码对应的处理能力，推进当前业务流程。
            "timestamp": int(time.time() * 1000), # 调用这行代码对应的处理能力，推进当前业务流程。
        },
    )


# 2. 所有 HTTP 异常（404/403/405 等）
@app.exception_handler(StarletteHTTPException)  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def http_exception_handler(request: Request, exc: StarletteHTTPException):  # 定义 http_exception_handler 函数，把这段可复用处理逻辑集中封装。
    return JSONResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        status_code=exc.status_code, # 设置 status_code，保存后续处理需要使用的值。
        content={ # 设置 content，保存后续处理需要使用的值。
            "code": exc.status_code, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "data": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "message": str(exc.detail) if exc.detail else "请求错误", # 调用这行代码对应的处理能力，推进当前业务流程。
            "timestamp": int(time.time() * 1000), # 调用这行代码对应的处理能力，推进当前业务流程。
        },
    )


# 3. 未捕获异常 → 500
@app.exception_handler(Exception)  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def global_exception_handler(request: Request, exc: Exception):  # 定义 global_exception_handler 函数，把这段可复用处理逻辑集中封装。
    logger.error(  # 记录运行日志，用于观察流程状态和排查问题。
        f"未捕获异常: {request.method} {request.url} - {exc}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        exc_info=True, # 设置 exc_info，保存后续处理需要使用的值。
    )
    return JSONResponse(  # 返回当前函数的处理结果或页面要渲染的结构。
        status_code=500, # 设置 status_code，保存后续处理需要使用的值。
        content={ # 设置 content，保存后续处理需要使用的值。
            "code": 500, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "data": None, # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "message": "服务器内部错误", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "timestamp": int(time.time() * 1000), # 调用这行代码对应的处理能力，推进当前业务流程。
        },
    )


# === 注册路由 ===
from app.routers import (  # 导入依赖模块或业务对象，供后续代码使用。
    admin, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    auction, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    charts, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    daily, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    diagnosis, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragon, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    intraday, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    news, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    newsnow, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    sentiment, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    system, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    theme_analysis, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    user, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)  # noqa: E402

app.include_router(daily.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(dragon.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(sentiment.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(news.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(auction.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(intraday.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(diagnosis.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(newsnow.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(theme_analysis.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(admin.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(user.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(system.router) # 调用这行代码对应的处理能力，推进当前业务流程。
app.include_router(charts.router) # 调用这行代码对应的处理能力，推进当前业务流程。


# === 健康检查 ===
@app.get("/api/health")  # 声明这个 FastAPI 接口的 HTTP 方法和 URL 路径。
async def health_check():  # 定义 health_check 函数，把这段可复用处理逻辑集中封装。
    return {"status": "ok", "timestamp": int(time.time() * 1000)}  # 返回当前函数的处理结果或页面要渲染的结构。
