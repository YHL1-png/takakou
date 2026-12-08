# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 个性化导学路由
==================================================================
 提供生成学习路径、获取学习任务、更新进度、断点续学接口。
 路由前缀：/api/learning
 阶段二：导学Agent以占位形式，阶段三填充真实实现。
==================================================================
"""

import json
from fastapi import APIRouter, Depends, HTTPException

import models
import schemas
from routers.auth import get_current_user
from agents.guide_agent import GuideAgent

# 创建路由器
router = APIRouter(prefix="/api/learning", tags=["个性化导学"])


# ------------------------------------------------------------------
# POST /api/learning/path — 生成个性化学习路径（需鉴权）
# ------------------------------------------------------------------
@router.post("/path")
async def generate_learning_path(user_id: int = Depends(get_current_user)):
    """
    根据用户画像 + 技能短板，调用导学Agent生成自适应学习路径。
    阶段二：Agent占位返回默认路径；阶段三替换为真实Agent调用。
    """
    # 读取用户画像
    profile_record = models.get_profile_by_user(user_id)
    if not profile_record:
        raise HTTPException(status_code=400, detail="尚未生成用户画像，请先完成职业测评")

    profile = json.loads(profile_record["profile_data"]) if profile_record["profile_data"] else {}
    skill_gaps = json.loads(profile_record["skill_gaps"]) if profile_record["skill_gaps"] else []

    # 读取全部技能，匹配短板技能ID
    all_skills = models.get_all_skills()
    gap_skill_ids = []
    for s in all_skills:
        if s["level"] == 3 and s["name"] in skill_gaps:
            gap_skill_ids.append(s)

    # ---- 调用导学Agent生成个性化学习路径 ----
    agent = GuideAgent()
    guide_result = agent.process(profile, gap_skill_ids)
    # 检查Agent是否返回错误
    if isinstance(guide_result, dict) and guide_result.get("error"):
        raise HTTPException(status_code=500, detail=f"学习路径生成失败: {guide_result.get('message')}")
    tasks = guide_result["tasks"]

    # 清除旧任务，持久化新任务
    conn = __import__("database").get_connection()
    try:
        conn.execute("DELETE FROM learning_task WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()

    created = models.create_tasks_batch(user_id, tasks)
    return schemas.success_response(data={
        "path": [t["name"] if "name" in t else t.get("content", "") for t in gap_skill_ids],
        "tasks": created,
    }, message="学习路径生成成功")


# ------------------------------------------------------------------
# GET /api/learning/tasks — 获取学习任务列表（需鉴权）
# ------------------------------------------------------------------
@router.get("/tasks")
async def get_learning_tasks(user_id: int = Depends(get_current_user)):
    """查询用户全部学习任务，按序排列，拆分为 pending 与 completed 两组。"""
    tasks = models.get_tasks_by_user(user_id)
    pending = [t for t in tasks if t["status"] == "未完成"]
    completed = [t for t in tasks if t["status"] == "已完成"]
    return schemas.success_response(data={
        "pending": pending,
        "completed": completed,
        "total": len(tasks),
    })


# ------------------------------------------------------------------
# PUT /api/learning/progress — 更新学习进度（需鉴权）
# ------------------------------------------------------------------
@router.put("/progress")
async def update_progress(req: schemas.TaskProgressUpdateRequest,
                          user_id: int = Depends(get_current_user)):
    """更新学习任务状态与进度，同步写入学习日志。"""
    task = models.get_task_by_id(req.task_id)
    if not task:
        raise HTTPException(status_code=404, detail="学习任务不存在")
    models.update_task_status(req.task_id, req.status, req.progress)
    # 写入学习日志
    models.create_log(user_id, f"更新任务「{task['content']}」进度为{req.progress}%，状态：{req.status}")
    return schemas.success_response(message="学习进度更新成功")


# ------------------------------------------------------------------
# GET /api/learning/resume — 断点续学（需鉴权）
# ------------------------------------------------------------------
@router.get("/resume")
async def resume_learning(user_id: int = Depends(get_current_user)):
    """
    查询最近未完成任务定位中断位置，无历史则返回首任务。
    """
    tasks = models.get_tasks_by_user(user_id)
    if not tasks:
        return schemas.success_response(data={"task": None, "message": "暂无学习任务，请先生成学习路径"})
    # 找到第一个未完成任务
    pending = [t for t in tasks if t["status"] == "未完成"]
    if pending:
        return schemas.success_response(data={
            "task": pending[0],
            "message": f"继续学习：{pending[0]['content']}",
            "pending_count": len(pending),
        })
    else:
        return schemas.success_response(data={
            "task": None,
            "message": "所有学习任务已完成，建议参加阶段测评检验学习成果",
            "pending_count": 0,
        })


# ------------------------------------------------------------------
# 占位导学Agent：为短板技能生成学习任务（阶段三替换）
# ------------------------------------------------------------------
def _placeholder_guide(gap_skills: list) -> list:
    """
    占位导学逻辑，为每个短板技能生成学习任务。
    阶段三将由 GuideAgent.rule_process() 替换。
    """
    # 技能-资源映射表
    resource_map = {
        "Python": "https://docs.python.org/zh-cn/3/tutorial/",
        "FastAPI": "https://fastapi.tiangolo.com/zh/tutorial/",
        "SQL": "https://www.runoob.com/sql/sql-tutorial.html",
        "SQLite": "https://www.sqlite.org/docs.html",
        "MySQL": "https://dev.mysql.com/doc/",
        "Java": "https://docs.oracle.com/javase/tutorial/",
        "Git": "https://git-scm.com/book/zh/v2",
        "Docker": "https://docs.docker.com/get-started/",
        "Redis": "https://redis.io/docs/",
        "Django": "https://docs.djangoproject.com/zh-hans/",
        "Go": "https://tour.go-zh.org/",
    }
    tasks = []
    for idx, s in enumerate(gap_skills):
        name = s["name"]
        tasks.append({
            "skill_id": s["id"],
            "content": f"系统学习{name}基础知识：核心概念、语法要点、实践练习",
            "resource_url": resource_map.get(name, ""),
            "order_num": idx + 1,
        })
    return tasks