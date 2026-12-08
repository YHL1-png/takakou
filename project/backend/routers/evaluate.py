# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 学习评估复盘路由
==================================================================
 提供获取阶段测评试卷、提交答卷生成报告、查询学习报告接口。
 路由前缀：/api/evaluate
 阶段二：评估Agent以占位形式，阶段三填充真实实现。
==================================================================
"""

import json
from fastapi import APIRouter, Depends, HTTPException

import models
import schemas
from routers.auth import get_current_user
from agents.evaluate_agent import EvaluateAgent

# 创建路由器
router = APIRouter(prefix="/api/evaluate", tags=["学习评估"])


# ------------------------------------------------------------------
# GET /api/evaluate/exam/{skill_id} — 获取阶段测评试卷（需鉴权）
# ------------------------------------------------------------------
@router.get("/exam/{skill_id}")
async def get_exam(skill_id: int, user_id: int = Depends(get_current_user)):
    """查询指定技能的阶段测评试卷，返回题目集合。"""
    exam = models.get_exam_by_skill(skill_id)
    if not exam:
        raise HTTPException(status_code=404, detail="该技能暂无阶段测评试卷")
    return schemas.success_response(data={
        "exam_id": exam["id"],
        "title": exam["title"],
        "skill_id": exam["skill_id"],
        "questions": json.loads(exam["questions"]),
    })


# ------------------------------------------------------------------
# POST /api/evaluate/submit — 提交测评答卷（需鉴权）
# ------------------------------------------------------------------
@router.post("/submit")
async def submit_exam(req: schemas.ExamSubmitRequest, user_id: int = Depends(get_current_user)):
    """
    提交阶段测评答卷，调用评估Agent批改并生成报告。
    阶段二：Agent占位返回默认评分；阶段三替换为真实Agent调用。
    """
    exam = models.get_exam_by_id(req.exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="试卷不存在")

    questions = json.loads(exam["questions"])
    standard = json.loads(exam["standard_answers"])

    # ---- 调用评估Agent批改并生成报告 ----
    agent = EvaluateAgent()
    result = agent.process(req.answers, questions, standard)
    # 检查Agent是否返回错误
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=500, detail=f"评估失败: {result.get('message')}")

    # 持久化测评结果
    models.create_exam_result(
        user_id=user_id,
        exam_id=req.exam_id,
        answers=json.dumps(req.answers, ensure_ascii=False),
        score=result["score"],
        mastery=json.dumps(result["mastery"], ensure_ascii=False),
        report_text=result["report_text"],
    )

    return schemas.success_response(data=result, message="测评提交成功")


# ------------------------------------------------------------------
# GET /api/evaluate/report — 查询学习报告（需鉴权）
# ------------------------------------------------------------------
@router.get("/report")
async def get_report(user_id: int = Depends(get_current_user)):
    """查询用户最近一次测评结果，返回图表数据与文字报告。"""
    result = models.get_latest_result_by_user(user_id)
    if not result:
        raise HTTPException(status_code=404, detail="暂无学习报告，请先完成阶段测评")
    mastery = json.loads(result["mastery"]) if result["mastery"] else []
    # 组装图表数据
    mastery_chart = {
        "categories": [m["knowledge"] for m in mastery],
        "values": [m["mastery_rate"] for m in mastery],
    }
    return schemas.success_response(data={
        "score": result["score"],
        "mastery_chart": mastery_chart,
        "report_text": result["report_text"],
        "created_at": result["created_at"],
    })


# ------------------------------------------------------------------
# 占位评估Agent：简单批改（阶段三替换）
# ------------------------------------------------------------------
def _placeholder_evaluate(answers: list, questions: list, standard: list) -> dict:
    """
    占位评估逻辑，简单批改并生成报告。
    阶段三将由 EvaluateAgent.rule_process() 替换。
    """
    # 构建标准答案映射
    std_map = {s["id"]: s for s in standard}
    q_map = {q["id"]: q for q in questions}

    total_score = 0
    mastery = []
    correct_count = 0

    for ans in answers:
        qid = ans.get("id")
        user_answer = ans.get("answer", "")
        std = std_map.get(qid)
        q = q_map.get(qid)
        if not std or not q:
            continue

        is_correct = False
        if q["type"] == "choice":
            # 选择题精确匹配
            is_correct = user_answer.strip() == std["answer"].strip()
        elif q["type"] == "short_answer":
            # 简答题关键词匹配
            keywords = std.get("keywords", [])
            matched = sum(1 for kw in keywords if kw.lower() in user_answer.lower())
            is_correct = matched >= len(keywords) * 0.5  # 匹配50%以上关键词算正确

        score = q["score"] if is_correct else 0
        total_score += score
        if is_correct:
            correct_count += 1

        mastery.append({
            "knowledge": f"第{qid}题",
            "mastery_rate": 100 if is_correct else 0,
            "score": score,
            "max_score": q["score"],
        })

    # 生成文字报告
    overall_rate = (total_score / sum(q["score"] for q in questions)) * 100 if questions else 0
    if overall_rate >= 80:
        level = "优秀"
        advice = "掌握情况良好，建议挑战更高难度的技术课题。"
    elif overall_rate >= 60:
        level = "良好"
        advice = "基础掌握尚可，建议针对薄弱知识点加强练习。"
    else:
        level = "需加强"
        advice = "建议重新学习相关知识点，结合实践项目巩固理解。"

    report_text = (
        f"【阶段测评报告】\n\n"
        f"总分：{total_score} / {sum(q['score'] for q in questions)}\n"
        f"正确率：{overall_rate:.1f}%\n"
        f"掌握等级：{level}\n\n"
        f"各题掌握情况：\n"
    )
    for m in mastery:
        report_text += f"  {m['knowledge']}：{m['score']}/{m['max_score']}分\n"
    report_text += f"\n学习建议：{advice}\n"
    report_text += "（注：当前为规则框架批改，接入大模型后将提供更精准的评估）"

    return {
        "score": total_score,
        "max_score": sum(q["score"] for q in questions),
        "correct_count": correct_count,
        "total_count": len(questions),
        "mastery": mastery,
        "report_text": report_text,
    }