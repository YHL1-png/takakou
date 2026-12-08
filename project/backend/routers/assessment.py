# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 职业测评与用户画像路由
==================================================================
 提供获取测评问卷、分步暂存、提交测评生成三维画像、查询画像接口。
 路由前缀：/api/assessment
 阶段二：Agent调用以占位形式，阶段三填充真实实现。
==================================================================
"""

from fastapi import APIRouter, Depends, HTTPException

import models
import schemas
import database
from routers.auth import get_current_user
from agents.assessment_agent import AssessmentAgent

# 创建路由器
router = APIRouter(prefix="/api/assessment", tags=["职业测评"])

# 服务端内存缓存：分步暂存问卷答案（按 user_id 索引）
_draft_cache: dict = {}


# ------------------------------------------------------------------
# 分步问卷结构定义（3步：基础能力/职业意向/性格倾向）
# ------------------------------------------------------------------
def _build_questionnaire() -> dict:
    """
    构建分步问卷结构。
    返回3步问卷，每步含多道题目，题目类型为 choice（单选）或 scale（1-5量表）。
    """
    return {
        "steps": [
            {
                "step": 1,
                "title": "基础能力评估",
                "description": "请评估您在以下技术领域的基础水平",
                "questions": [
                    {"id": "q1_1", "type": "scale", "question": "您的 Python 编程基础水平？", "min": 1, "max": 5},
                    {"id": "q1_2", "type": "scale", "question": "您的数据库（SQL）基础水平？", "min": 1, "max": 5},
                    {"id": "q1_3", "type": "scale", "question": "您的数据结构与算法基础水平？", "min": 1, "max": 5},
                    {"id": "q1_4", "type": "scale", "question": "您的计算机网络基础水平？", "min": 1, "max": 5},
                    {"id": "q1_5", "type": "scale", "question": "您的操作系统基础水平？", "min": 1, "max": 5},
                ]
            },
            {
                "step": 2,
                "title": "职业意向调查",
                "description": "请告诉我们您的职业目标与偏好",
                "questions": [
                    {"id": "q2_1", "type": "choice", "question": "您最想从事的方向是？",
                     "options": ["后端开发工程师", "前端开发工程师", "全栈开发工程师", "数据工程师", "算法工程师"]},
                    {"id": "q2_2", "type": "choice", "question": "您偏好哪种开发模式？",
                     "options": ["独立开发", "团队协作", "开源社区贡献"]},
                    {"id": "q2_3", "type": "scale", "question": "您对当前方向的兴趣程度？", "min": 1, "max": 5},
                ]
            },
            {
                "step": 3,
                "title": "性格倾向测评",
                "description": "了解您的学习风格与性格特点",
                "questions": [
                    {"id": "q3_1", "type": "choice", "question": "您遇到难题时的第一反应？",
                     "options": ["独立查阅资料解决", "向他人请教", "先放一放稍后再看", "动手实验试错"]},
                    {"id": "q3_2", "type": "choice", "question": "您的学习偏好？",
                     "options": ["系统化按部就班", "项目驱动实战", "视频教程为主", "阅读文档为主"]},
                    {"id": "q3_3", "type": "choice", "question": "您更看重？",
                     "options": ["代码质量与规范", "快速交付结果", "技术深度与原理", "团队沟通协作"]},
                    {"id": "q3_4", "type": "scale", "question": "您的自学驱动力？", "min": 1, "max": 5},
                ]
            }
        ]
    }


# ------------------------------------------------------------------
# GET /api/assessment/questionnaire — 获取测评问卷（需鉴权）
# ------------------------------------------------------------------
@router.get("/questionnaire")
async def get_questionnaire(user_id: int = Depends(get_current_user)):
    """返回分步问卷结构，前端按步骤展示。"""
    return schemas.success_response(data=_build_questionnaire())


# ------------------------------------------------------------------
# POST /api/assessment/draft — 分步暂存答案（需鉴权）
# ------------------------------------------------------------------
@router.post("/draft")
async def save_draft(req: schemas.DraftRequest, user_id: int = Depends(get_current_user)):
    """分步暂存问卷答案至服务端内存缓存。"""
    if user_id not in _draft_cache:
        _draft_cache[user_id] = {}
    _draft_cache[user_id][f"step_{req.step}"] = req.answers
    return schemas.success_response(message=f"第{req.step}步答案已暂存")


# ------------------------------------------------------------------
# POST /api/assessment/submit — 提交测评答案（需鉴权）
# ------------------------------------------------------------------
@router.post("/submit")
async def submit_assessment(req: schemas.SubmitRequest,
                            user_id: int = Depends(get_current_user)):
    """
    提交完整测评答案，调用测评Agent生成三维用户画像。
    阶段二：Agent占位返回默认画像；阶段三替换为真实Agent调用。
    """
    # 检查是否已有画像
    existing_profile = models.get_profile_by_user(user_id)
    if existing_profile and not req.force_update:
        raise HTTPException(status_code=409, detail="已有用户画像，如需更新请确认覆盖")

    # ---- 调用测评Agent生成三维用户画像 ----
    agent = AssessmentAgent()
    profile = agent.process(req.answers)
    # 检查Agent是否返回错误
    if isinstance(profile, dict) and profile.get("error"):
        raise HTTPException(status_code=500, detail=f"画像生成失败: {profile.get('message')}")

    # 持久化画像
    import json
    record = models.upsert_profile(
        user_id=user_id,
        ability=json.dumps(profile["ability"], ensure_ascii=False),
        career=json.dumps(profile["career"], ensure_ascii=False),
        personality=json.dumps(profile["personality"], ensure_ascii=False),
        skill_gaps=json.dumps(profile["skill_gaps"], ensure_ascii=False),
        profile_data=json.dumps(profile, ensure_ascii=False),
    )
    # 记录测评答卷
    models.create_assessment_record(user_id, json.dumps(req.answers, ensure_ascii=False), profile.get("score"))

    # 清理暂存缓存
    _draft_cache.pop(user_id, None)

    return schemas.success_response(data=profile, message="用户画像生成成功")


# ------------------------------------------------------------------
# GET /api/assessment/profile — 查询用户画像（需鉴权）
# ------------------------------------------------------------------
@router.get("/profile")
async def get_assessment_profile(user_id: int = Depends(get_current_user)):
    """查询当前用户的三维画像数据。"""
    record = models.get_profile_by_user(user_id)
    if not record:
        raise HTTPException(status_code=404, detail="尚未生成用户画像，请先完成职业测评")
    import json
    return schemas.success_response(data={
        "ability": json.loads(record["ability"]) if record["ability"] else None,
        "career": json.loads(record["career"]) if record["career"] else None,
        "personality": json.loads(record["personality"]) if record["personality"] else None,
        "skill_gaps": json.loads(record["skill_gaps"]) if record["skill_gaps"] else None,
        "updated_at": record["updated_at"],
    })


# ------------------------------------------------------------------
# 占位测评Agent：返回默认三维画像（阶段三替换为真实Agent）
# ------------------------------------------------------------------
def _placeholder_assessment(answers: dict) -> dict:
    """
    占位测评逻辑，返回默认三维画像。
    阶段三将由 AssessmentAgent.rule_process() 替换。
    """
    return {
        "ability": {
            "编程基础": 60, "数据库": 50, "算法": 45,
            "计算机网络": 40, "操作系统": 40, "总分": 47
        },
        "career": {
            "目标岗位": "后端开发工程师", "匹配度": 70,
            "方向偏好": "团队协作", "兴趣度": 4
        },
        "personality": {
            "标签": ["独立思考", "注重实践", "持续学习"],
            "学习风格": "项目驱动实战", "驱动力": 4
        },
        "skill_gaps": ["Python", "FastAPI", "SQL", "数据库设计"],
        "score": 47.0,
    }