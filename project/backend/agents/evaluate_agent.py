# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 评估Agent（EvaluateAgent）
==================================================================
 批改阶段性测评，统计各知识点掌握程度，生成可视化学习评估报告。
 选择题精确匹配，简答题关键词匹配评分。
==================================================================
"""

from typing import Dict, Any, List
from agents.base_agent import BaseAgent


class EvaluateAgent(BaseAgent):
    """
    评估Agent：批改测评答卷，统计掌握度，生成学习报告。
    """

    def rule_process(self, answers: List[Dict], questions: List[Dict],
                     standard: List[Dict]) -> Dict[str, Any]:
        """
        规则框架处理：批改答卷并生成评估报告。
        :param answers: 用户答卷列表 [{id, answer}]
        :param questions: 题目列表 [{id, type, question, score, ...}]
        :param standard: 标准答案列表 [{id, answer, keywords}]
        :return: {score, max_score, mastery, report_text, weak_points}
        """
        # 批改答卷
        grading_results = self.grade_answers(answers, questions, standard)
        # 计算掌握度
        mastery = self.calc_mastery(grading_results, questions)
        # 生成报告
        report_text = self.generate_report(grading_results, mastery, questions)

        total_score = sum(r["score"] for r in grading_results)
        max_score = sum(q["score"] for q in questions)
        correct_count = sum(1 for r in grading_results if r["is_correct"])

        # 提取薄弱知识点
        weak_points = [m["knowledge"] for m in mastery if m["mastery_rate"] < 60]

        return {
            "score": total_score,
            "max_score": max_score,
            "correct_count": correct_count,
            "total_count": len(questions),
            "mastery": mastery,
            "report_text": report_text,
            "weak_points": weak_points,
        }

    def grade_answers(self, answers: List[Dict], questions: List[Dict],
                      standard: List[Dict]) -> List[Dict[str, Any]]:
        """
        逐题批改答卷。
        选择题精确匹配，简答题关键词匹配评分。
        """
        std_map = {s["id"]: s for s in standard}
        q_map = {q["id"]: q for q in questions}
        results = []

        for ans in answers:
            qid = ans.get("id")
            user_answer = str(ans.get("answer", "")).strip()
            std = std_map.get(qid)
            q = q_map.get(qid)

            if not std or not q:
                results.append({
                    "question_id": qid, "is_correct": False,
                    "score": 0, "max_score": 0, "user_answer": user_answer,
                })
                continue

            is_correct = False
            earned_score = 0

            if q["type"] == "choice":
                # 选择题精确匹配
                is_correct = user_answer.lower() == std["answer"].strip().lower()
                earned_score = q["score"] if is_correct else 0
            elif q["type"] == "short_answer":
                # 简答题关键词匹配评分
                keywords = std.get("keywords", [])
                if keywords:
                    matched = sum(1 for kw in keywords if kw.lower() in user_answer.lower())
                    match_rate = matched / len(keywords)
                    is_correct = match_rate >= 0.5
                    earned_score = int(q["score"] * match_rate)
                else:
                    is_correct = user_answer.lower() == std["answer"].strip().lower()
                    earned_score = q["score"] if is_correct else 0

            results.append({
                "question_id": qid,
                "is_correct": is_correct,
                "score": earned_score,
                "max_score": q["score"],
                "user_answer": user_answer,
                "question": q.get("question", ""),
            })

        return results

    def calc_mastery(self, grading_results: List[Dict], questions: List[Dict]) -> List[Dict[str, Any]]:
        """
        统计各知识点（题目）掌握率。
        """
        mastery = []
        for r in grading_results:
            qid = r["question_id"]
            q = next((x for x in questions if x["id"] == qid), None)
            knowledge = q.get("question", f"第{qid}题") if q else f"第{qid}题"
            # 截取问题前20字作为知识点名称
            knowledge_short = knowledge[:20] + "..." if len(knowledge) > 20 else knowledge
            mastery_rate = int((r["score"] / r["max_score"]) * 100) if r["max_score"] > 0 else 0
            mastery.append({
                "knowledge": knowledge_short,
                "mastery_rate": mastery_rate,
                "score": r["score"],
                "max_score": r["max_score"],
                "is_correct": r["is_correct"],
            })
        return mastery

    def generate_report(self, grading_results: List[Dict], mastery: List[Dict],
                        questions: List[Dict]) -> str:
        """
        生成文字评估报告。
        含总体得分评价、薄弱知识点指出、针对性学习建议。
        """
        total_score = sum(r["score"] for r in grading_results)
        max_score = sum(q["score"] for q in questions)
        overall_rate = (total_score / max_score * 100) if max_score > 0 else 0
        correct_count = sum(1 for r in grading_results if r["is_correct"])

        # 评定等级
        if overall_rate >= 90:
            level, emoji = "优秀", "🌟"
            advice = "掌握情况非常出色！建议挑战更高难度的技术课题，并尝试将所学知识应用到实际项目中。"
        elif overall_rate >= 75:
            level, emoji = "良好", "👍"
            advice = "掌握情况良好。建议针对个别薄弱知识点进行专项练习，同时拓展相关技术广度。"
        elif overall_rate >= 60:
            level, emoji = "及格", "📚"
            advice = "基础掌握尚可，但仍有提升空间。建议重新梳理薄弱知识点，结合实践项目加深理解。"
        else:
            level, emoji = "需加强", "💪"
            advice = "当前掌握程度需要加强。建议回到学习路径重新学习相关知识点，多做练习，遇到问题及时在智能答疑中提问。"

        # 构建报告文本
        report = f"{'=' * 40}\n"
        report += f"  【阶段测评评估报告】\n"
        report += f"{'=' * 40}\n\n"
        report += f"📊 总分：{total_score} / {max_score}\n"
        report += f"📈 正确率：{overall_rate:.1f}%\n"
        report += f"✅ 正确题数：{correct_count} / {len(questions)}\n"
        report += f"🏆 掌握等级：{level} {emoji}\n\n"
        report += f"{'─' * 40}\n"
        report += f"  各题掌握情况\n"
        report += f"{'─' * 40}\n"
        for m in mastery:
            status = "✅" if m["is_correct"] else "❌"
            report += f"  {status} {m['knowledge']}：{m['score']}/{m['max_score']}分（掌握度{m['mastery_rate']}%）\n"

        # 薄弱知识点
        weak = [m for m in mastery if m["mastery_rate"] < 60]
        if weak:
            report += f"\n{'─' * 40}\n"
            report += f"  ⚠️ 薄弱知识点\n"
            report += f"{'─' * 40}\n"
            for w in weak:
                report += f"  • {w['knowledge']}（掌握度{w['mastery_rate']}%）\n"

        report += f"\n{'─' * 40}\n"
        report += f"  💡 学习建议\n"
        report += f"{'─' * 40}\n"
        report += f"  {advice}\n\n"

        return report

    def llm_process(self, answers: List[Dict], questions: List[Dict],
                    standard: List[Dict]) -> Dict[str, Any]:
        """
        大模型处理：将答卷发送给华为大模型进行更精准的批改与评估。
        预留华为大模型 API 接入位。
        """
        return super().llm_process(answers, questions, standard)