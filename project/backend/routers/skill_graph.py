# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 岗位技能图谱路由
==================================================================
 提供获取技能树（ECharts格式）、更新掌握状态、查询技能详情接口。
 路由前缀：/api/skill
 技能树颜色映射：已掌握→#FB7299（粉）、学习中→#00A1D6（蓝）、未学习→#C0C0C0（灰）
==================================================================
"""

from fastapi import APIRouter, Depends, HTTPException

import models
import schemas
from routers.auth import get_current_user

# 创建路由器
router = APIRouter(prefix="/api/skill", tags=["技能图谱"])

# 掌握状态颜色映射
_STATUS_COLORS = {
    "已掌握": "#FB7299",   # B站粉
    "学习中": "#00A1D6",   # B站蓝
    "未学习": "#C0C0C0",   # 灰色
}


# ------------------------------------------------------------------
# GET /api/skill/tree — 获取技能树ECharts JSON（需鉴权）
# ------------------------------------------------------------------
@router.get("/tree")
async def get_skill_tree(user_id: int = Depends(get_current_user)):
    """
    查询全部技能 + 当前用户掌握状态，组装 ECharts tree 格式 JSON。
    返回递归嵌套的树结构，叶子节点含 value/skill_id/desc/itemStyle.color。
    """
    all_skills = models.get_all_skills()
    user_skills = models.get_user_skills(user_id)
    # 用户掌握状态映射：skill_id -> {status, progress}
    status_map = {us["skill_id"]: us for us in user_skills}

    # 构建技能索引
    skill_map = {s["id"]: s for s in all_skills}
    # 按父级分组
    children_map = {}
    for s in all_skills:
        pid = s["parent_id"]
        if pid not in children_map:
            children_map[pid] = []
        children_map[pid].append(s)

    # 递归构建 ECharts tree 节点
    def build_node(skill: dict) -> dict:
        """递归构建技能树节点。"""
        sid = skill["id"]
        node = {
            "name": skill["name"],
            "skill_id": sid,
            "level": skill["level"],
            "desc": skill.get("description", ""),
            "job": skill.get("job", ""),
        }
        # 叶子节点（level=3）添加掌握状态与颜色
        if skill["level"] == 3:
            us = status_map.get(sid)
            status = us["status"] if us else "未学习"
            progress = us["progress"] if us else 0
            node["value"] = 1
            node["status"] = status
            node["progress"] = progress
            node["itemStyle"] = {"color": _STATUS_COLORS.get(status, "#C0C0C0")}
        # 递归子节点
        children = children_map.get(sid, [])
        if children:
            node["children"] = [build_node(c) for c in children]
        return node

    # 从根节点（parent_id=None）开始构建
    roots = children_map.get(None, [])
    tree_data = [build_node(r) for r in roots]

    return schemas.success_response(data=tree_data)


# ------------------------------------------------------------------
# PUT /api/skill/status — 更新技能掌握状态（需鉴权）
# ------------------------------------------------------------------
@router.put("/status")
async def update_skill_status(req: schemas.SkillStatusUpdateRequest,
                               user_id: int = Depends(get_current_user)):
    """更新用户对某技能的掌握状态与进度。"""
    skill = models.get_skill_by_id(req.skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")
    models.upsert_user_skill(user_id, req.skill_id, req.status, req.progress)
    return schemas.success_response(message="技能状态更新成功")


# ------------------------------------------------------------------
# GET /api/skill/detail/{skill_id} — 查询技能详情（需鉴权）
# ------------------------------------------------------------------
@router.get("/detail/{skill_id}")
async def get_skill_detail(skill_id: int, user_id: int = Depends(get_current_user)):
    """查询技能详情，含层级、父级名称、所属岗位、掌握状态。"""
    skill = models.get_skill_by_id(skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")
    # 查询父级技能名称
    parent_name = None
    if skill["parent_id"]:
        parent = models.get_skill_by_id(skill["parent_id"])
        if parent:
            parent_name = parent["name"]
    # 查询用户掌握状态
    user_skills = models.get_user_skills(user_id)
    us = next((x for x in user_skills if x["skill_id"] == skill_id), None)
    return schemas.success_response(data={
        "id": skill["id"],
        "name": skill["name"],
        "level": skill["level"],
        "parent_id": skill["parent_id"],
        "parent_name": parent_name,
        "job": skill["job"],
        "description": skill["description"],
        "status": us["status"] if us else "未学习",
        "progress": us["progress"] if us else 0,
    })