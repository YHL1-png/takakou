# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 答疑Agent（QAAgent）
==================================================================
 接收用户专业技术提问，检索内置知识库，返回专业解答。
 支持对话上下文连贯，对非专业闲聊内容引导回专业学习话题。
==================================================================
"""

from typing import Dict, Any, List
from agents.base_agent import BaseAgent


class QAAgent(BaseAgent):
    """
    答疑Agent：基于关键词匹配检索知识库，组织专业解答。
    """

    # 内置知识库（技能知识点 → 解答内容）
    _KNOWLEDGE_BASE = {
        "python": {
            "keywords": ["python", "py", "蟒蛇"],
            "answer": (
                "Python 是一种高级编程语言，以简洁易读的语法和强大的标准库著称。\n"
                "主要特点：\n"
                "1. 动态类型，无需声明变量类型\n"
                "2. 支持面向对象、函数式、过程式编程\n"
                "3. 丰富的第三方库生态（NumPy/Pandas/FastAPI等）\n"
                "4. 跨平台运行，解释型语言\n\n"
                "学习建议：从基础语法开始，逐步掌握函数、类、模块，再学习异步编程与性能优化。"
            )
        },
        "fastapi": {
            "keywords": ["fastapi", "fast api", "异步框架"],
            "answer": (
                "FastAPI 是一个现代、高性能的 Python Web 框架，基于 ASGI 标准。\n"
                "主要特点：\n"
                "1. 原生异步支持，性能接近 NodeJS/Go\n"
                "2. 基于 Pydantic 的自动数据校验与类型提示\n"
                "3. 自动生成 OpenAPI/Swagger 交互式文档\n"
                "4. 内置依赖注入系统\n\n"
                "依赖注入示例：\n"
                "  def get_db(): ...\n"
                "  @app.get('/')\n"
                "  def index(db = Depends(get_db)): ...\n\n"
                "学习建议：先掌握 Python 基础与异步语法，再学习 FastAPI 路由、依赖注入与中间件。"
            )
        },
        "sql": {
            "keywords": ["sql", "查询", "数据库语言"],
            "answer": (
                "SQL（Structured Query Language）是用于管理关系型数据库的标准查询语言。\n"
                "核心操作：\n"
                "1. DQL：SELECT 查询数据\n"
                "2. DML：INSERT/UPDATE/DELETE 修改数据\n"
                "3. DDL：CREATE/ALTER/DROP 定义结构\n"
                "4. DCL：GRANT/REVOKE 权限控制\n\n"
                "常用查询：SELECT * FROM table WHERE condition GROUP BY col HAVING cond ORDER BY col\n\n"
                "学习建议：从基本查询开始，逐步掌握多表连接、子查询、窗口函数与索引优化。"
            )
        },
        "sqlite": {
            "keywords": ["sqlite", "嵌入式数据库", "轻量数据库"],
            "answer": (
                "SQLite 是一个轻量级的嵌入式关系型数据库引擎。\n"
                "主要特点：\n"
                "1. 零配置，无需安装服务端，单文件存储整个数据库\n"
                "2. 支持 SQL 标准语法，ACID 事务\n"
                "3. 跨平台，适合移动端与小型应用\n"
                "4. Python 标准库内置 sqlite3 模块\n\n"
                "Python 操作示例：\n"
                "  import sqlite3\n"
                "  conn = sqlite3.connect('test.db')\n"
                "  conn.execute('CREATE TABLE ...')\n\n"
                "学习建议：适合本地开发与原型设计，生产环境大规模应用建议使用 MySQL/PostgreSQL。"
            )
        },
        "git": {
            "keywords": ["git", "版本控制", "代码管理"],
            "answer": (
                "Git 是一个分布式版本控制系统，用于跟踪代码变更与协作开发。\n"
                "常用命令：\n"
                "1. git init / clone：初始化/克隆仓库\n"
                "2. git add / commit：暂存/提交变更\n"
                "3. git branch / merge：分支管理\n"
                "4. git push / pull：远程同步\n\n"
                "学习建议：掌握基本工作流后，学习分支策略（Git Flow）、冲突解决与代码审查。"
            )
        },
        "docker": {
            "keywords": ["docker", "容器", "容器化"],
            "answer": (
                "Docker 是一个容器化平台，将应用及其依赖打包为标准化容器。\n"
                "核心概念：\n"
                "1. 镜像（Image）：只读模板，包含应用运行环境\n"
                "2. 容器（Container）：镜像的运行实例\n"
                "3. Dockerfile：镜像构建脚本\n"
                "4. Compose：多容器编排工具\n\n"
                "学习建议：从 Dockerfile 编写开始，逐步掌握镜像优化、多容器编排与 CI/CD 集成。"
            )
        },
        "redis": {
            "keywords": ["redis", "缓存", "内存数据库"],
            "answer": (
                "Redis 是一个高性能的内存键值数据库，常用作缓存与消息队列。\n"
                "支持的数据结构：\n"
                "1. String：字符串\n"
                "2. List：列表\n"
                "3. Hash：哈希表\n"
                "4. Set / Sorted Set：集合/有序集合\n\n"
                "学习建议：从基本数据操作开始，逐步掌握持久化、主从复制与集群方案。"
            )
        },
        "数据库设计": {
            "keywords": ["数据库设计", "表设计", "er图", "范式"],
            "answer": (
                "数据库设计是构建高效、规范的数据存储结构的过程。\n"
                "核心原则：\n"
                "1. 范式化：1NF（原子性）→ 2NF（消除部分依赖）→ 3NF（消除传递依赖）→ BCNF\n"
                "2. ER建模：实体-关系图，识别实体、属性与关系\n"
                "3. 主键设计：选择稳定唯一的字段作为主键\n"
                "4. 索引优化：为高频查询字段建立索引\n\n"
                "学习建议：从 ER 图开始，逐步掌握范式化、反范式化与性能优化。"
            )
        },
        "依赖注入": {
            "keywords": ["依赖注入", "di", "depends", "控制反转", "ioc"],
            "answer": (
                "依赖注入（Dependency Injection）是一种设计模式，将依赖对象的创建与管理交给框架。\n"
                "FastAPI 中的依赖注入：\n"
                "  from fastapi import Depends\n"
                "  def get_db():\n"
                "      db = SessionLocal()\n"
                "      try: yield db\n"
                "      finally: db.close()\n"
                "  \n"
                "  @app.get('/items')\n"
                "  def list_items(db = Depends(get_db)): ...\n\n"
                "优点：解耦、可测试、可复用。FastAPI 自动解析依赖链并注入。"
            )
        },
        "异步": {
            "keywords": ["异步", "async", "await", "协程"],
            "answer": (
                "异步编程是一种并发编程模型，通过 async/await 语法实现非阻塞IO。\n"
                "Python 异步基础：\n"
                "  async def fetch_data():\n"
                "      await asyncio.sleep(1)\n"
                "      return 'data'\n\n"
                "FastAPI 原生支持异步：\n"
                "  @app.get('/')\n"
                "  async def index():\n"
                "      data = await fetch_data()\n"
                "      return {'data': data}\n\n"
                "优点：高并发、低资源消耗。适合IO密集型场景。"
            )
        },
    }

    # 闲聊引导语
    _CHAT_REDIRECT = (
        "我是您的专业技术学习助手，主要解答编程、数据库、框架等技术问题。\n"
        "您可以问我关于 Python、FastAPI、SQL、数据库设计等方面的问题，"
        "我会尽力为您提供专业解答。让我们一起专注技术学习吧！"
    )

    # 通用解答模板
    _GENERIC_ANSWER = (
        "关于您的问题，我目前的知识库中暂无精确匹配。\n"
        "建议您：\n"
        "1. 查阅官方文档了解核心概念\n"
        "2. 在技能图谱中标记相关技能的学习状态\n"
        "3. 尝试换个关键词描述您的问题\n\n"
        "您也可以尝试问我关于 Python、FastAPI、SQL、数据库设计等具体技术问题。"
    )

    def rule_process(self, question: str, history: List[Dict] = None) -> str:
        """
        规则框架处理：检索知识库并组织专业解答。
        :param question: 用户提问
        :param history: 对话历史
        :return: 专业解答文本
        """
        # 检索知识库
        matches = self.search_knowledge_base(question)
        # 组织解答
        answer = self.compose_answer(matches, question, history or [])
        return answer

    def search_knowledge_base(self, question: str) -> List[Dict[str, Any]]:
        """
        基于关键词匹配检索内置知识库。
        :return: 匹配的知识条目列表
        """
        question_lower = question.lower()
        matches = []
        for key, entry in self._KNOWLEDGE_BASE.items():
            for kw in entry["keywords"]:
                if kw in question_lower:
                    matches.append({"key": key, "answer": entry["answer"], "keyword": kw})
                    break  # 每个条目只匹配一次
        return matches

    def compose_answer(self, matches: List[Dict], question: str, history: List[Dict]) -> str:
        """
        组织专业解答文本。
        结合对话历史实现上下文连贯。
        """
        # 判断是否为闲聊内容
        chat_keywords = ["你好", "hello", "hi", "谢谢", "再见", "你是谁", "名字", "吃饭", "天气"]
        if any(kw in question.lower() for kw in chat_keywords) and not matches:
            return self._CHAT_REDIRECT

        if not matches:
            # 检查历史中是否有相关上下文
            context_ref = ""
            for h in history[-3:]:  # 查看最近3条历史
                if h.get("role") == "user":
                    past_matches = self.search_knowledge_base(h.get("text", ""))
                    if past_matches:
                        context_ref = f"\n\n（结合您之前关于「{h['text']}」的提问）"
                        matches = past_matches
                        break
            if not matches:
                return self._GENERIC_ANSWER + context_ref

        # 组织匹配到的解答
        if len(matches) == 1:
            return matches[0]["answer"]
        else:
            # 多个匹配，合并解答
            result = "您的问题涉及多个技术领域，以下是相关解答：\n\n"
            for i, m in enumerate(matches[:3], 1):  # 最多展示3个
                result += f"【{i}】{m['key'].upper()}\n{m['answer']}\n\n"
            return result.strip()

    def llm_process(self, question: str, history: List[Dict] = None) -> str:
        """
        大模型处理：将问题与历史发送给华为大模型生成更精准的解答。
        预留华为大模型 API 接入位。
        """
        return super().llm_process(question, history)