# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 用户管理路由
==================================================================
 提供用户注册、登录、获取个人档案、更新昵称、查询历史学习记录接口。
 路由前缀：/api/user
==================================================================
"""

from fastapi import APIRouter, Depends, HTTPException

import models
import schemas
from routers.auth import hash_password, verify_password, create_token, get_current_user

# 创建路由器，前缀 /api/user
router = APIRouter(prefix="/api/user", tags=["用户管理"])


# ------------------------------------------------------------------
# POST /api/user/register — 用户注册
# ------------------------------------------------------------------
@router.post("/register")
async def register(req: schemas.RegisterRequest):
    """
    用户注册接口。
    校验账号唯一性，bcrypt 加密密码后写入数据库。
    """
    # 检查账号是否已存在
    existing = models.get_user_by_account(req.account)
    if existing:
        raise HTTPException(status_code=409, detail="该账号已存在，请更换账号或直接登录")
    # 加密密码并创建用户
    hashed = hash_password(req.password)
    user = models.create_user(req.account, hashed, req.nickname)
    return schemas.success_response(
        data={"id": user["id"], "account": user["account"], "nickname": user["nickname"]},
        message="注册成功"
    )


# ------------------------------------------------------------------
# POST /api/user/login — 用户登录
# ------------------------------------------------------------------
@router.post("/login")
async def login(req: schemas.LoginRequest):
    """
    用户登录接口。
    校验账号密码，生成 JWT Token 返回。
    """
    user = models.get_user_by_account(req.account)
    if not user:
        raise HTTPException(status_code=401, detail="账号不存在")
    if not verify_password(req.password, user["password"]):
        raise HTTPException(status_code=401, detail="密码错误")
    # 生成 JWT Token
    token = create_token(user["id"])
    return schemas.success_response(
        data={
            "token": token,
            "user": {
                "id": user["id"],
                "account": user["account"],
                "nickname": user["nickname"],
            }
        },
        message="登录成功"
    )


# ------------------------------------------------------------------
# GET /api/user/profile — 获取个人档案（需鉴权）
# ------------------------------------------------------------------
@router.get("/profile")
async def get_profile(user_id: int = Depends(get_current_user)):
    """
    获取个人档案接口。
    返回用户基本信息 + 最近学习记录。
    """
    user = models.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    # 查询历史学习记录（最近10条）
    logs = models.get_logs_by_user(user_id)[:10]
    return schemas.success_response(data={
        "id": user["id"],
        "account": user["account"],
        "nickname": user["nickname"],
        "created_at": user["created_at"],
        "recent_logs": logs,
    })


# ------------------------------------------------------------------
# PUT /api/user/nickname — 更新昵称（需鉴权）
# ------------------------------------------------------------------
@router.put("/nickname")
async def update_nickname(req: schemas.NicknameUpdateRequest,
                          user_id: int = Depends(get_current_user)):
    """更新用户昵称接口。"""
    success = models.update_nickname(user_id, req.nickname)
    if not success:
        raise HTTPException(status_code=404, detail="用户不存在")
    return schemas.success_response(message="昵称更新成功")


# ------------------------------------------------------------------
# GET /api/user/history — 查询历史学习记录（需鉴权）
# ------------------------------------------------------------------
@router.get("/history")
async def get_history(user_id: int = Depends(get_current_user)):
    """
    查询用户全部历史学习记录，按时间倒序排列。
    """
    logs = models.get_logs_by_user(user_id)
    return schemas.success_response(data=logs)