# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 智能答疑路由
==================================================================
 提供用户提问与查询对话历史接口。
 路由前缀：/api/qa
 阶段二：答疑Agent以占位形式，阶段三填充真实实现。
 对话历史存储在 learning_log 表中（content 字段以 JSON 格式保存 role+text）。
==================================================================
"""

import json
from fastapi import APIRouter, Depends, HTTPException

import models
import schemas
from routers.auth import get_current_user
from agents.qa_agent import QAAgent

# 创建路由器
router = APIRouter(prefix="/api/qa", tags=["智能答疑"])


# ------------------------------------------------------------------
# POST /api/qa/ask — 用户提问（需鉴权）
# ------------------------------------------------------------------
@router.post("/ask")
async def ask_question(req: schemas.AskRequest, user_id: int = Depends(get_current_user)):
    """
    用户提交问题，调用答疑Agent返回专业解答。
    保存对话记录（user与agent各一条）至 learning_log 表。
    阶段二：Agent占位返回默认解答；阶段三替换为真实Agent调用。
    """
    # 查询对话历史（最近10条）
    logs = models.get_logs_by_user(user_id)[:10]
    history = []
    for log in logs:
        try:
            msg = json.loads(log["content"])
            if isinstance(msg, dict) and "role" in msg:
                history.append(msg)
        except (json.JSONDecodeError, TypeError):
            pass
    history.reverse()  # 按时间正序

    # ---- 调用答疑Agent返回专业解答 ----
    agent = QAAgent()
    answer = agent.process(req.question, history)
    # 检查Agent是否返回错误
    if isinstance(answer, dict) and answer.get("error"):
        answer = f"抱歉，解答生成遇到问题: {answer.get('message')}"

    # 保存对话记录
    models.create_log(user_id, json.dumps({"role": "user", "text": req.question}, ensure_ascii=False))
    models.create_log(user_id, json.dumps({"role": "agent", "text": answer}, ensure_ascii=False))

    return schemas.success_response(data={"answer": answer, "question": req.question})


# ------------------------------------------------------------------
# GET /api/qa/history — 查询对话历史（需鉴权）
# ------------------------------------------------------------------
@router.get("/history")
async def get_qa_history(user_id: int = Depends(get_current_user)):
    """查询用户全部对话历史，按时间正序返回 conversations 列表。"""
    logs = models.get_logs_by_user(user_id)
    conversations = []
    for log in reversed(logs):  # get_logs_by_user 返回倒序，需反转为正序
        try:
            msg = json.loads(log["content"])
            if isinstance(msg, dict) and "role" in msg:
                conversations.append({
                    "role": msg["role"],
                    "text": msg["text"],
                    "time": log["created_at"],
                })
        except (json.JSONDecodeError, TypeError):
            pass
    return schemas.success_response(data=conversations)


# ------------------------------------------------------------------
# 占位答疑Agent：返回默认解答（阶段三替换）
# ------------------------------------------------------------------
def _placeholder_qa(question: str) -> str:
    """
    占位答疑逻辑，返回默认解答。
    阶段三将由 QAAgent.rule_process() 替换。
    """
    return (f"关于「{question}」的问题，这是一个技术学习相关的疑问。\n"
            f"建议您从以下几个方面入手：\n"
            f"1. 查阅官方文档了解核心概念\n"
            f"2. 通过实践项目加深理解\n"
            f"3. 在技能图谱中标记相关技能的学习状态\n\n"
            f"（注：当前为规则框架占位回答，接入大模型后将提供更专业的解答）")