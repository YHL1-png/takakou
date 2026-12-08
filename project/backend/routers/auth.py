# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou JWT 鉴权工具与依赖
==================================================================
 提供 JWT Token 生成与校验、密码 bcrypt 加密与验证、
 FastAPI 鉴权依赖 get_current_user。
==================================================================
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, Request
from jose import jwt, JWTError
import bcrypt

import config

# ------------------------------------------------------------------
# 密码加密函数（直接使用 bcrypt 库，兼容 bcrypt 5.x）
# ------------------------------------------------------------------
def hash_password(password: str) -> str:
    """使用 bcrypt 加密明文密码，返回哈希字符串。"""
    # bcrypt 要求密码不超过 72 字节，超长截断
    pwd_bytes = password.encode("utf-8")[:72]
    return bcrypt.hashpw(pwd_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """校验明文密码与哈希是否匹配。"""
    pwd_bytes = plain_password.encode("utf-8")[:72]
    hash_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(pwd_bytes, hash_bytes)


# ------------------------------------------------------------------
# JWT Token 生成与校验
# ------------------------------------------------------------------
def create_token(user_id: int) -> str:
    """
    生成 JWT Token。
    :param user_id: 用户ID
    :return: JWT Token 字符串
    """
    expire = datetime.now(timezone.utc) + timedelta(hours=config.TOKEN_EXPIRE_HOURS)
    payload = {
        "user_id": user_id,
        "exp": expire,
    }
    return jwt.encode(payload, config.SECRET_KEY, algorithm=config.JWT_ALGORITHM)


def verify_token(token: str) -> Optional[int]:
    """
    校验 JWT Token 并返回 user_id。
    :param token: JWT Token 字符串
    :return: 校验成功返回 user_id，失败返回 None
    """
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
        return payload.get("user_id")
    except JWTError:
        return None


# ------------------------------------------------------------------
# FastAPI 鉴权依赖
# ------------------------------------------------------------------
def get_current_user(request: Request) -> int:
    """
    FastAPI 依赖：从请求头 Authorization: Bearer <token> 解析并校验用户身份。
    校验失败抛出 401 异常，成功返回 user_id。
    """
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未提供有效的认证令牌")
    token = auth_header[7:]  # 去掉 "Bearer " 前缀
    user_id = verify_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="认证令牌无效或已过期")
    return user_id