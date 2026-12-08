# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 学习笔记AI总结路由
==================================================================
 提供笔记AI总结、保存、列表查询、详情查询、删除接口。
 路由前缀：/api/note
 零侵入新增：不改动任何现有路由代码。
==================================================================
"""

from fastapi import APIRouter, Depends, HTTPException, Query

import models
import schemas
from routers.auth import get_current_user
from agents.note_agent import NoteAgent

# 创建路由器
router = APIRouter(prefix="/api/note", tags=["学习笔记AI总结"])


# ------------------------------------------------------------------
# POST /api/note/summarize — AI总结笔记（需鉴权，不保存）
# ------------------------------------------------------------------
@router.post("/summarize")
async def summarize_note(req: schemas.NoteSummarizeRequest, user_id: int = Depends(get_current_user)):
    """
    提交笔记原文，调用NoteAgent生成摘要与核心知识点清单。
    仅返回AI总结结果，不保存到数据库。
    """
    agent = NoteAgent()
    result = agent.process(req.raw_text)

    # 检查Agent是否返回错误
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=500, detail=f"笔记总结生成失败: {result.get('message')}")

    return schemas.success_response(data=result)


# ------------------------------------------------------------------
# POST /api/note/save — 保存笔记及AI总结（需鉴权）
# ------------------------------------------------------------------
@router.post("/save")
async def save_note(req: schemas.NoteSaveRequest, user_id: int = Depends(get_current_user)):
    """
    保存笔记原文、AI摘要、核心知识点清单到数据库。
    返回新建的笔记记录（含笔记ID与创建时间）。
    """
    note = models.create_note(
        user_id=user_id,
        raw_text=req.raw_text,
        summary=req.summary,
        key_points=req.key_points,
    )
    if not note:
        raise HTTPException(status_code=500, detail="笔记保存失败")

    return schemas.success_response(data=note, message="笔记保存成功")


# ------------------------------------------------------------------
# GET /api/note/list — 查询用户笔记列表（需鉴权，分页）
# ------------------------------------------------------------------
@router.get("/list")
async def get_note_list(
    user_id: int = Depends(get_current_user),
    page: int = Query(1, ge=1, description="页码（从1开始）"),
    size: int = Query(10, ge=1, le=50, description="每页条数"),
):
    """
    分页查询当前用户的笔记列表，按创建时间倒序。
    返回列表（含摘要预览与知识点数量）及分页信息。
    """
    notes = models.get_notes_by_user(user_id, page, size)
    total = models.count_notes_by_user(user_id)

    return schemas.success_response(data={
        "list": notes,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size if size > 0 else 0,
    })


# ------------------------------------------------------------------
# GET /api/note/detail/{note_id} — 查询笔记详情（需鉴权）
# ------------------------------------------------------------------
@router.get("/detail/{note_id}")
async def get_note_detail(note_id: int, user_id: int = Depends(get_current_user)):
    """
    根据笔记ID查询单条笔记详情（含完整原文、摘要、知识点清单）。
    仅允许查询本人笔记，他人笔记返回404。
    """
    note = models.get_note_by_id(note_id)
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    if note["user_id"] != user_id:
        raise HTTPException(status_code=404, detail="笔记不存在")

    return schemas.success_response(data=note)


# ------------------------------------------------------------------
# DELETE /api/note/{note_id} — 删除笔记（需鉴权）
# ------------------------------------------------------------------
@router.delete("/{note_id}")
async def delete_note(note_id: int, user_id: int = Depends(get_current_user)):
    """
    删除指定笔记（物理删除）。
    仅允许删除本人笔记，他人笔记返回404。
    """
    note = models.get_note_by_id(note_id)
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    if note["user_id"] != user_id:
        raise HTTPException(status_code=404, detail="笔记不存在")

    affected = models.delete_note(note_id)
    if affected == 0:
        raise HTTPException(status_code=404, detail="笔记不存在")

    return schemas.success_response(message="笔记删除成功")