# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 接口入参出参 Pydantic 模型定义
==================================================================
 为全部 21 个接口定义请求模型与响应模型，包含字段校验规则。
 定义统一响应模型 ApiResponse 与辅助函数。
==================================================================
"""

from typing import Optional, Any, List, Dict, Literal
from pydantic import BaseModel, Field, field_validator


# ------------------------------------------------------------------
# 统一响应模型
# ------------------------------------------------------------------
class ApiResponse(BaseModel):
    """统一API响应格式：code + message + data"""
    code: int = 200                    # 状态码：200成功，400参数错误，401未授权，404不存在，409冲突，500服务异常
    message: str = "ok"                # 提示消息
    data: Optional[Any] = None         # 业务数据


def success_response(data: Any = None, message: str = "ok") -> dict:
    """构造成功响应字典。"""
    return {"code": 200, "message": message, "data": data}


def error_response(code: int, message: str) -> dict:
    """构造错误响应字典。"""
    return {"code": code, "message": message, "data": None}


# ------------------------------------------------------------------
# 用户模块请求模型
# ------------------------------------------------------------------
class RegisterRequest(BaseModel):
    """注册请求"""
    account: str = Field(..., min_length=2, max_length=50, description="登录账号")
    password: str = Field(..., min_length=6, max_length=100, description="密码")
    nickname: Optional[str] = Field(None, max_length=50, description="昵称")


class LoginRequest(BaseModel):
    """登录请求"""
    account: str = Field(..., description="登录账号")
    password: str = Field(..., description="密码")


class NicknameUpdateRequest(BaseModel):
    """更新昵称请求"""
    nickname: str = Field(..., min_length=1, max_length=50, description="新昵称")


# ------------------------------------------------------------------
# 职业测评模块请求模型
# ------------------------------------------------------------------
class DraftRequest(BaseModel):
    """分步暂存测评答案请求"""
    step: int = Field(..., ge=1, le=3, description="问卷步骤：1基础能力/2职业意向/3性格倾向")
    answers: Dict[str, Any] = Field(..., description="当前步骤的答案")


class SubmitRequest(BaseModel):
    """提交测评答案请求"""
    answers: Dict[str, Any] = Field(..., description="完整问卷答案")
    force_update: bool = Field(False, description="是否强制覆盖已有画像")


# ------------------------------------------------------------------
# 技能图谱模块请求模型
# ------------------------------------------------------------------
class SkillStatusUpdateRequest(BaseModel):
    """更新技能掌握状态请求"""
    skill_id: int = Field(..., description="技能ID")
    status: Literal["未学习", "学习中", "已掌握"] = Field(..., description="掌握状态")
    progress: int = Field(0, ge=0, le=100, description="学习进度0-100")


# ------------------------------------------------------------------
# 个性化导学模块请求模型
# ------------------------------------------------------------------
class TaskProgressUpdateRequest(BaseModel):
    """更新学习任务进度请求"""
    task_id: int = Field(..., description="任务ID")
    status: Literal["未完成", "已完成"] = Field(..., description="完成状态")
    progress: int = Field(0, ge=0, le=100, description="任务进度0-100")


# ------------------------------------------------------------------
# 智能答疑模块请求模型
# ------------------------------------------------------------------
class AskRequest(BaseModel):
    """智能答疑提问请求"""
    question: str = Field(..., min_length=1, max_length=500, description="用户提问内容")

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, v: str) -> str:
        """校验问题不能为空或纯空格。"""
        if not v.strip():
            raise ValueError("问题不能为空")
        return v.strip()


# ------------------------------------------------------------------
# 学习评估模块请求模型
# ------------------------------------------------------------------
class ExamSubmitRequest(BaseModel):
    """提交阶段测评答卷请求"""
    exam_id: int = Field(..., description="试卷ID")
    answers: List[Dict[str, Any]] = Field(..., description="用户答卷列表")

# ------------------------------------------------------------------
# 学习笔记AI总结模块请求模型（学习笔记AI总结功能）
# ------------------------------------------------------------------
class NoteSummarizeRequest(BaseModel):
    """笔记AI总结请求：提交原文生成摘要与知识点清单"""
    raw_text: str = Field(..., min_length=1, max_length=10000, description="笔记原文")

    @field_validator("raw_text")
    @classmethod
    def raw_text_not_blank(cls, v: str) -> str:
        """校验笔记原文不能为空或纯空格。"""
        if not v.strip():
            raise ValueError("笔记内容不能为空")
        return v.strip()


class NoteSaveRequest(BaseModel):
    """笔记保存请求：保存原文+AI摘要+知识点清单"""
    raw_text: str = Field(..., min_length=1, max_length=10000, description="笔记原文")
    summary: str = Field(..., min_length=1, max_length=2000, description="AI生成的摘要")
    key_points: List[str] = Field(..., min_length=1, max_length=15, description="核心知识点清单（1-15条）")

    @field_validator("raw_text")
    @classmethod
    def raw_text_not_blank(cls, v: str) -> str:
        """校验笔记原文不能为空或纯空格。"""
        if not v.strip():
            raise ValueError("笔记内容不能为空")
        return v.strip()

    @field_validator("summary")
    @classmethod
    def summary_not_blank(cls, v: str) -> str:
        """校验摘要不能为空或纯空格。"""
        if not v.strip():
            raise ValueError("摘要不能为空")
        return v.strip()

    @field_validator("key_points")
    @classmethod
    def key_points_validate(cls, v: List[str]) -> List[str]:
        """校验知识点列表：每条非空且长度≤200字符。"""
        validated = []
        for i, kp in enumerate(v):
            kp_stripped = kp.strip()
            if not kp_stripped:
                raise ValueError(f"第{i+1}条知识点不能为空")
            if len(kp_stripped) > 200:
                raise ValueError(f"第{i+1}条知识点长度不能超过200字符")
            validated.append(kp_stripped)
        return validated