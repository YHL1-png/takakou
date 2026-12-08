# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 后端应用入口
==================================================================
 FastAPI 应用实例创建、CORS 配置、数据库自动初始化、静态资源挂载、
 全局异常处理、路由注册。
 开发模式：直接 python main.py 启动，自动初始化数据库与建表。
==================================================================
"""

import os
import sys
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

import config
import database

# ------------------------------------------------------------------
# 日志配置（控制台 + 文件双输出）
# ------------------------------------------------------------------
# 日志文件目录：开发模式在 backend 目录，打包模式在 exe 同级目录
_log_dir = os.path.dirname(os.path.abspath(__file__))
if getattr(sys, "frozen", False):
    _log_dir = os.path.dirname(sys.executable)
os.makedirs(_log_dir, exist_ok=True)

_log_fh = logging.FileHandler(
    os.path.join(_log_dir, "takakou.log"), encoding="utf-8"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(), _log_fh],
)

# 让 uvicorn 与 HTTP 访问日志也写入同一份 takakou.log
for _name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
    _lg = logging.getLogger(_name)
    _lg.handlers.clear()
    _lg.addHandler(_log_fh)
    _lg.propagate = False
    _lg.setLevel(logging.INFO)

logger = logging.getLogger("takakou")


# ------------------------------------------------------------------
# 应用生命周期管理：启动时初始化数据库，关闭时清理
# ------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理器，替代已弃用的 on_event。"""
    # ---- 启动阶段 ----
    logger.info("=" * 50)
    logger.info("Takakou 后端服务正在启动...")
    logger.info(f"数据库路径: {database.DB_FILE}")
    logger.info(f"大模型启用状态: {'已启用' if config.LLM_ENABLED else '未启用（使用规则框架）'}")
    logger.info("=" * 50)
    database.init_db()        # 初始化数据库表
    database.init_seed_data() # 初始化种子数据
    logger.info("数据库初始化完成，服务就绪")
    yield
    # ---- 关闭阶段 ----
    logger.info("Takakou 后端服务已停止")


# ------------------------------------------------------------------
# FastAPI 应用实例创建
# ------------------------------------------------------------------
app = FastAPI(
    title="Takakou AI智能体专业技术自主学习平台",
    description="基于AI多智能体协同的个性化技术学习系统后端API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 跨域中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,    # 允许的来源
    allow_credentials=True,                # 允许携带 Cookie
    allow_methods=["*"],                   # 允许所有 HTTP 方法
    allow_headers=["*"],                   # 允许所有请求头
)


# ------------------------------------------------------------------
# 全局异常处理器
# ------------------------------------------------------------------
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """请求参数校验异常 → 400"""
    logger.warning(f"参数校验失败: {exc.errors()}")
    return JSONResponse(
        status_code=400,
        content={"code": 400, "message": "请求参数校验失败", "data": None,
                 "detail": exc.errors()}
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP 异常 → 对应状态码"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "message": exc.detail, "data": None}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """未捕获异常 → 500 兜底"""
    logger.error(f"未处理异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务内部异常，请稍后重试", "data": None}
    )


# ------------------------------------------------------------------
# 健康检查接口
# ------------------------------------------------------------------
@app.get("/api/health")
async def health_check():
    """健康检查接口，用于前端确认后端服务是否在线。"""
    return {"code": 200, "message": "ok", "data": {"status": "running"}}


# ------------------------------------------------------------------
# 路由注册：挂载全部7个业务路由模块
# ------------------------------------------------------------------
from routers import user, assessment, skill_graph, learning, qa, evaluate, note

app.include_router(user.router)           # 用户管理：注册/登录/档案/历史
app.include_router(assessment.router)     # 职业测评：问卷/暂存/提交/画像
app.include_router(skill_graph.router)    # 技能图谱：技能树/状态更新/详情
app.include_router(learning.router)       # 个性化导学：路径/任务/进度/续学
app.include_router(qa.router)             # 智能答疑：提问/历史
app.include_router(evaluate.router)       # 学习评估：试卷/提交/报告
app.include_router(note.router)           # 学习笔记AI总结：总结/保存/列表/详情/删除
logger.info("全部7个业务路由已注册")


# ------------------------------------------------------------------
# 前端静态资源挂载
# ------------------------------------------------------------------
def _mount_frontend():
    """
    挂载前端静态资源目录，使 http://127.0.0.1:8000/index.html 可访问。
    兼容开发模式与 PyInstaller 打包模式。
    """
    if getattr(sys, "frozen", False):
        # 打包模式：前端资源在可执行文件同级 frontend 目录
        frontend_path = os.path.join(os.path.dirname(sys.executable), "frontend")
    else:
        # 开发模式：相对于 backend 目录的 ../frontend
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        frontend_path = os.path.join(backend_dir, config.FRONTEND_DIR)

    if os.path.isdir(frontend_path):
        app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
        logger.info(f"前端静态资源已挂载: {frontend_path}")
    else:
        logger.warning(f"前端目录不存在: {frontend_path}，静态资源未挂载")


_mount_frontend()


# ------------------------------------------------------------------
# 开发模式启动入口
# ------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    logger.info(f"启动开发服务器: http://{config.HOST}:{config.PORT}/")
    uvicorn.run(
        app,
        host=config.HOST,
        port=config.PORT,
        log_level="info"
    )