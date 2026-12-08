# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 测评Agent（AssessmentAgent）
==================================================================
 接收用户问卷答案，分析基础能力、职业目标、性格特点，
 生成【能力-性格-职业】三维用户画像，并计算技能短板。
==================================================================
"""

from typing import Dict, Any, List
from agents.base_agent import BaseAgent


class AssessmentAgent(BaseAgent):
    """
    测评Agent：分析问卷答案，生成三维用户画像。
    三维画像 = 能力维度 + 性格维度 + 职业维度
    """

    # 基础能力维度映射（问卷题目ID → 能力维度名称）
    _ABILITY_MAP = {
        "q1_1": "编程基础",
        "q1_2": "数据库",
        "q1_3": "算法",
        "q1_4": "计算机网络",
        "q1_5": "操作系统",
    }

    # 性格标签映射（问卷题目ID+答案 → 性格标签）
    _PERSONALITY_MAP = {
        "q3_1": {
            "独立查阅资料解决": "独立思考",
            "向他人请教": "善于沟通",
            "先放一放稍后再看": "沉稳冷静",
            "动手实验试错": "实践导向",
        },
        "q3_2": {
            "系统化按部就班": "系统思维",
            "项目驱动实战": "实践导向",
            "视频教程为主": "视觉学习",
            "阅读文档为主": "深度阅读",
        },
        "q3_3": {
            "代码质量与规范": "注重质量",
            "快速交付结果": "结果导向",
            "技术深度与原理": "追求深度",
            "团队沟通协作": "团队协作",
        },
    }

    # 岗位所需技能映射
    _JOB_SKILLS = {
        "后端开发工程师": ["Python", "FastAPI", "SQL", "SQLite", "Git", "Docker", "Redis"],
        "前端开发工程师": ["Python", "Git"],
        "全栈开发工程师": ["Python", "FastAPI", "SQL", "Git", "Docker"],
        "数据工程师": ["Python", "SQL", "Redis"],
        "算法工程师": ["Python", "Go"],
    }

    def rule_process(self, answers: Dict[str, Any]) -> Dict[str, Any]:
        """
        规则框架处理：分析问卷答案生成三维画像。
        :param answers: 完整问卷答案字典
        :return: 三维用户画像 {ability, career, personality, skill_gaps, score}
        """
        ability = self.analyze_ability(answers)
        career = self.analyze_career(answers)
        personality = self.analyze_personality(answers)

        # 计算技能短板：目标岗位所需技能 - 已掌握技能（此处假设用户暂无已掌握技能）
        target_job = career["目标岗位"]
        required_skills = self._JOB_SKILLS.get(target_job, [])
        # 根据能力评分推断已掌握的技能
        mastered = []
        if ability.get("编程基础", 0) >= 4:
            mastered.append("Python")
        if ability.get("数据库", 0) >= 4:
            mastered.extend(["SQL", "SQLite"])
        skill_gaps = [s for s in required_skills if s not in mastered]

        # 计算综合得分
        ability_avg = sum(ability.values()) / len(ability) if ability else 0
        score = ability_avg * 20  # 转换为0-100分

        return {
            "ability": ability,
            "career": career,
            "personality": personality,
            "skill_gaps": skill_gaps,
            "score": round(score, 1),
        }

    def analyze_ability(self, answers: Dict[str, Any]) -> Dict[str, int]:
        """
        分析基础能力维度。
        将量表答案（1-5）映射为能力评分（0-100）。
        """
        ability = {}
        total = 0
        count = 0
        for qid, dim_name in self._ABILITY_MAP.items():
            val = answers.get(qid, 3)  # 默认中等水平
            if isinstance(val, (int, float)):
                score = int(val * 20)  # 1→20, 5→100
                ability[dim_name] = score
                total += score
                count += 1
            else:
                ability[dim_name] = 60
                total += 60
                count += 1
        ability["总分"] = int(total / count) if count > 0 else 0
        return ability

    def analyze_personality(self, answers: Dict[str, Any]) -> Dict[str, Any]:
        """
        分析性格维度。
        根据性格题答案生成性格标签列表与学习风格。
        """
        tags = []
        for qid, mapping in self._PERSONALITY_MAP.items():
            ans = answers.get(qid, "")
            if ans in mapping:
                tag = mapping[ans]
                if tag not in tags:
                    tags.append(tag)

        # 如果没有匹配到任何标签，添加默认标签
        if not tags:
            tags = ["持续学习", "注重实践"]

        # 学习风格
        learning_style = answers.get("q3_2", "项目驱动实战")
        # 驱动力
        drive = answers.get("q3_4", 3)
        if isinstance(drive, str):
            drive = 3

        return {
            "标签": tags,
            "学习风格": learning_style,
            "驱动力": drive if isinstance(drive, int) else 3,
        }

    def analyze_career(self, answers: Dict[str, Any]) -> Dict[str, Any]:
        """
        分析职业维度。
        根据职业意向题确定目标岗位与匹配度。
        """
        target_job = answers.get("q2_1", "后端开发工程师")
        direction = answers.get("q2_2", "团队协作")
        interest = answers.get("q2_3", 3)
        if isinstance(interest, str):
            interest = 3

        # 计算匹配度（基于兴趣度与基础能力）
        match_score = int(interest * 20)  # 1→20, 5→100
        # 确保匹配度在合理范围
        match_score = max(40, min(95, match_score + 50))

        return {
            "目标岗位": target_job,
            "匹配度": match_score,
            "方向偏好": direction,
            "兴趣度": interest if isinstance(interest, int) else 3,
        }

    def llm_process(self, answers: Dict[str, Any]) -> Dict[str, Any]:
        """
        大模型处理：将问卷答案发送给华为大模型生成更精准的画像。
        预留华为大模型 API 接入位。

        华为大模型调用示例：
            prompt = f"请根据以下问卷答案生成三维用户画像：{answers}"
            result = call_huawei_llm(prompt)
            return parse_profile(result)
        """
        return super().llm_process(answers)