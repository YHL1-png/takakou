# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 导学Agent（GuideAgent）
==================================================================
 读取用户画像 + 技能图谱短板，动态生成个性化学习路线，
 拆分学习任务，推送学习资源，支持根据评估反馈自适应调整。
==================================================================
"""

from typing import Dict, Any, List
from agents.base_agent import BaseAgent


class GuideAgent(BaseAgent):
    """
    导学Agent：基于用户画像与技能短板生成个性化学习路径。
    """

    # 技能学习优先级（基础技能优先学习）
    _SKILL_PRIORITY = {
        "Python": 1, "SQL": 2, "Java": 1, "Go": 1,
        "FastAPI": 3, "Django": 3, "Git": 2, "Docker": 3,
        "SQLite": 3, "MySQL": 3, "Redis": 4,
    }

    # 技能-资源映射表
    _RESOURCE_MAP = {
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

    # 技能-学习任务模板
    _TASK_TEMPLATES = {
        "Python": ["学习Python基础语法与数据类型", "掌握Python函数与模块化编程", "练习Python面向对象编程与异常处理"],
        "FastAPI": ["学习FastAPI路由与路径参数", "掌握FastAPI依赖注入与中间件", "实践FastAPI项目结构与数据库集成"],
        "SQL": ["学习SQL基本查询语句(SELECT/WHERE)", "掌握SQL多表连接与子查询", "练习SQL聚合函数与分组统计"],
        "SQLite": ["了解SQLite特性与适用场景", "学习SQLite数据库操作API", "实践SQLite与Python集成开发"],
        "Git": ["学习Git基本命令(init/add/commit)", "掌握Git分支管理与合并", "练习Git远程仓库与协作流程"],
        "Docker": ["了解Docker容器化概念", "学习Dockerfile编写与镜像构建", "实践Docker Compose多容器编排"],
        "Redis": ["了解Redis数据结构与应用场景", "学习Redis基本命令操作", "实践Redis与Python集成缓存"],
        "Java": ["学习Java基础语法与面向对象", "掌握Java集合框架与异常处理", "练习Java多线程与IO操作"],
        "Go": ["学习Go基础语法与并发模型", "掌握Go标准库与错误处理", "练习Go Web服务开发"],
        "Django": ["学习Django项目结构与MTV模式", "掌握Django ORM与表单处理", "实践Django视图模板与中间件"],
        "MySQL": ["了解MySQL架构与存储引擎", "学习MySQL高级查询与索引优化", "实践MySQL事务与权限管理"],
    }

    def rule_process(self, profile: Dict[str, Any], gaps: List[Dict]) -> Dict[str, Any]:
        """
        规则框架处理：生成个性化学习路径与任务。
        :param profile: 用户画像
        :param gaps: 短板技能列表（含id, name等字段）
        :return: {path, tasks} 学习路径与任务列表
        """
        # 按优先级排序短板技能
        sequence = self.plan_sequence(gaps)
        # 拆分学习任务
        tasks = self.split_tasks(sequence)
        # 匹配学习资源
        tasks = self.match_resources(tasks)

        return {
            "path": [s["name"] for s in sequence],
            "tasks": tasks,
        }

    def plan_sequence(self, gaps: List[Dict]) -> List[Dict]:
        """
        按技能依赖关系与层级排序短板技能。
        基础技能（优先级低）排在前面优先学习。
        """
        def get_priority(skill):
            name = skill.get("name", "")
            return self._SKILL_PRIORITY.get(name, 5)
        return sorted(gaps, key=get_priority)

    def split_tasks(self, sequence: List[Dict]) -> List[Dict]:
        """
        为每个短板技能拆分具体学习任务。
        根据技能名称匹配任务模板，无模板则生成通用任务。
        """
        tasks = []
        order = 0
        for skill in sequence:
            name = skill.get("name", "未知技能")
            skill_id = skill.get("id")
            templates = self._TASK_TEMPLATES.get(name, [f"系统学习{name}基础知识与核心概念"])
            for template in templates:
                order += 1
                tasks.append({
                    "skill_id": skill_id,
                    "skill_name": name,
                    "content": template,
                    "order_num": order,
                })
        return tasks

    def match_resources(self, tasks: List[Dict]) -> List[Dict]:
        """
        为任务匹配推荐学习资源URL。
        """
        for task in tasks:
            skill_name = task.get("skill_name", "")
            task["resource_url"] = self._RESOURCE_MAP.get(skill_name, "")
        return tasks

    def adjust_path(self, feedback: Dict[str, Any]) -> List[Dict]:
        """
        根据评估Agent反馈触发自适应调整。
        针对未掌握知识点补充学习任务。
        :param feedback: 评估反馈，含未掌握知识点列表
        :return: 补充的学习任务列表
        """
        weak_points = feedback.get("weak_points", [])
        extra_tasks = []
        for idx, point in enumerate(weak_points):
            extra_tasks.append({
                "skill_name": point,
                "content": f"针对薄弱知识点「{point}」进行专项复习与强化练习",
                "resource_url": self._RESOURCE_MAP.get(point, ""),
                "order_num": 100 + idx,  # 补充任务排在后面
            })
        return extra_tasks

    def llm_process(self, profile: Dict[str, Any], gaps: List[Dict]) -> Dict[str, Any]:
        """
        大模型处理：将用户画像与短板发送给华为大模型生成更精准的学习路径。
        预留华为大模型 API 接入位。
        """
        return super().llm_process(profile, gaps)