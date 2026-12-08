# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 数据库连接与初始化模块
==================================================================
 使用 Python 标准库 sqlite3 实现本地单文件数据库，无需额外安装数据库服务。
 包含：连接管理、9 张表建表 SQL、种子数据初始化。
 全部使用相对路径，数据库文件存放在 backend/data/ 目录下。
==================================================================
"""

import os
import sys
import sqlite3
import json
from datetime import datetime

import config


# ------------------------------------------------------------------
# 路径处理：兼容开发模式与 PyInstaller 打包模式
# ------------------------------------------------------------------
def _get_base_dir():
    """
    获取后端基础目录绝对路径。
    - 开发模式：返回 database.py 所在目录（backend/）
    - 打包模式：返回可执行文件所在目录
    确保数据库文件始终在正确的相对位置生成。
    """
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后，可执行文件目录
        return os.path.dirname(sys.executable)
    else:
        # 开发模式，当前文件所在目录
        return os.path.dirname(os.path.abspath(__file__))



# 数据库文件绝对路径（由相对路径拼接基础目录得到）
BASE_DIR = _get_base_dir()
DB_FILE = os.path.join(BASE_DIR, config.DB_PATH)
# 确保数据目录存在
os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)


# ------------------------------------------------------------------
# 连接管理
# ------------------------------------------------------------------
def get_connection():
    """
    获取 SQLite 数据库连接。
    每次请求创建新连接，用完即关，开启外键约束支持级联操作。
    返回 sqlite3.Connection 对象，row_factory 设为 Row 方便按字段名取值。
    """
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    # 开启外键约束，支持级联删除
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ------------------------------------------------------------------
# 建表 SQL 定义（9 张表）
# ------------------------------------------------------------------
# 每张表使用 CREATE TABLE IF NOT EXISTS，可重复执行不报错

_CREATE_TABLES = """
-- 1. 用户表：存储注册用户基本信息
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- 用户ID（自增主键）
    account     TEXT    UNIQUE NOT NULL,            -- 登录账号（唯一）
    password    TEXT    NOT NULL,                   -- 加密后的密码（bcrypt）
    nickname    TEXT,                               -- 用户昵称
    created_at  TEXT    NOT NULL                    -- 注册时间（ISO格式字符串）
);

-- 2. 用户画像表：存储测评Agent生成的三维用户画像
CREATE TABLE IF NOT EXISTS user_profile (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- 记录ID
    user_id     INTEGER NOT NULL,                   -- 关联用户ID
    ability     TEXT,                               -- 能力维度画像（JSON字符串）
    career      TEXT,                               -- 职业维度画像（JSON字符串）
    personality TEXT,                               -- 性格维度画像（JSON字符串）
    skill_gaps  TEXT,                               -- 技能短板列表（JSON字符串）
    profile_data TEXT,                              -- 完整三维画像汇总（JSON字符串）
    updated_at  TEXT,                               -- 最近更新时间
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 3. 测评记录表：存储用户每次职业测评的答卷与得分
CREATE TABLE IF NOT EXISTS assessment_record (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- 记录ID
    user_id     INTEGER NOT NULL,                   -- 关联用户ID
    answers     TEXT    NOT NULL,                   -- 测评答卷（JSON字符串）
    score       REAL,                               -- 测评得分
    created_at  TEXT    NOT NULL,                   -- 测评时间
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 4. 岗位技能表：存储岗位技能树结构（分层树形）
CREATE TABLE IF NOT EXISTS skill (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- 技能ID
    name        TEXT    NOT NULL,                   -- 技能名称
    level       INTEGER NOT NULL,                   -- 技能层级：1=岗位根, 2=分类, 3=叶子技能
    parent_id   INTEGER,                            -- 父级技能ID（根节点为NULL）
    job         TEXT,                               -- 所属岗位名称
    description TEXT,                               -- 技能描述说明
    FOREIGN KEY (parent_id) REFERENCES skill(id)
);

-- 5. 用户技能掌握表：记录用户对各技能的掌握状态与进度
CREATE TABLE IF NOT EXISTS user_skill (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- 记录ID
    user_id     INTEGER NOT NULL,                   -- 关联用户ID
    skill_id    INTEGER NOT NULL,                   -- 关联技能ID
    status      TEXT    DEFAULT '未学习',            -- 掌握状态：未学习/学习中/已掌握
    progress    INTEGER DEFAULT 0,                  -- 学习进度：0-100
    UNIQUE (user_id, skill_id),                     -- 联合唯一约束：一个用户对一个技能只有一条记录
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skill(id) ON DELETE CASCADE
);

-- 6. 学习任务表：导学Agent生成的个性化学习任务
CREATE TABLE IF NOT EXISTS learning_task (
    id           INTEGER PRIMARY KEY AUTOINCREMENT, -- 任务ID
    user_id      INTEGER NOT NULL,                  -- 关联用户ID
    skill_id     INTEGER,                           -- 关联技能ID
    content      TEXT    NOT NULL,                  -- 任务内容描述
    resource_url TEXT,                              -- 推荐学习资源链接
    status       TEXT    DEFAULT '未完成',           -- 完成状态：未完成/已完成
    progress     INTEGER DEFAULT 0,                 -- 任务进度：0-100
    order_num    INTEGER DEFAULT 0,                 -- 排序序号（学习路径顺序）
    created_at   TEXT,                              -- 任务创建时间
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skill(id)
);

-- 7. 学习记录表：记录用户学习行为日志
CREATE TABLE IF NOT EXISTS learning_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- 记录ID
    user_id     INTEGER NOT NULL,                   -- 关联用户ID
    content     TEXT,                               -- 学习内容记录
    created_at  TEXT    NOT NULL,                   -- 学习时间
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 8. 阶段测评表：存储阶段性测评试卷与参考答案
CREATE TABLE IF NOT EXISTS phase_exam (
    id              INTEGER PRIMARY KEY AUTOINCREMENT, -- 试卷ID
    skill_id        INTEGER,                           -- 所属技能ID
    title           TEXT,                              -- 试卷标题
    questions       TEXT    NOT NULL,                  -- 测评题目（JSON字符串）
    standard_answers TEXT    NOT NULL,                 -- 参考答案（JSON字符串）
    FOREIGN KEY (skill_id) REFERENCES skill(id)
);

-- 9. 测评结果表：存储用户阶段测评结果与评估Agent生成的报告
CREATE TABLE IF NOT EXISTS exam_result (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- 结果ID
    user_id     INTEGER NOT NULL,                   -- 关联用户ID
    exam_id     INTEGER NOT NULL,                   -- 关联试卷ID
    answers     TEXT,                               -- 用户答卷（JSON字符串）
    score       REAL,                               -- 测评得分
    mastery     TEXT,                               -- 各知识点掌握情况（JSON字符串）
    report_text TEXT,                               -- 评估Agent生成的文字报告
    created_at  TEXT    NOT NULL,                   -- 测评时间
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (exam_id) REFERENCES phase_exam(id)
);

-- 10. 学习笔记表：存储用户笔记原文与AI生成的总结（学习笔记AI总结功能）
CREATE TABLE IF NOT EXISTS notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- 笔记ID
    user_id     INTEGER NOT NULL,                   -- 关联用户ID
    raw_text    TEXT    NOT NULL,                   -- 笔记原文
    summary     TEXT    NOT NULL,                   -- AI生成的摘要
    key_points  TEXT    NOT NULL,                   -- 核心知识点清单（JSON字符串）
    created_at  TEXT    NOT NULL,                   -- 创建时间
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 笔记表索引：加速按用户分页查询
CREATE INDEX IF NOT EXISTS idx_notes_user_created ON notes(user_id, created_at DESC);
"""


def init_db():
    """
    初始化数据库：执行全部 9 张表的建表 SQL。
    使用 CREATE TABLE IF NOT EXISTS，可安全重复调用。
    建表操作在事务中执行，确保原子性。
    """
    conn = get_connection()
    try:
        conn.executescript(_CREATE_TABLES)
        conn.commit()
        print("[数据库] 9 张表初始化完成")
    except Exception as e:
        conn.rollback()
        print(f"[数据库] 建表失败: {e}")
        raise
    finally:
        conn.close()


# ------------------------------------------------------------------
# 种子数据初始化
# ------------------------------------------------------------------
def init_seed_data():
    """
    初始化种子数据：建表后检查 skill 表是否为空，为空则插入预设数据。
    包含：
    1. 岗位技能树（后端开发工程师岗位下编程语言/框架工具/数据库三大分类及叶子技能）
    2. 阶段测评试卷（为 FastAPI 技能配置一份试卷）
    全部在事务中执行，确保数据一致性。
    """
    conn = get_connection()
    try:
        # 检查 skill 表是否已有数据
        count = conn.execute("SELECT COUNT(*) as c FROM skill").fetchone()["c"]
        if count > 0:
            print("[数据库] 种子数据已存在，跳过初始化")
            return

        now = datetime.now().isoformat()

        # ---- 1. 插入岗位技能树种子数据 ----
        # 岗位根节点（level=1）
        job_id = conn.execute(
            "INSERT INTO skill (name, level, parent_id, job, description) VALUES (?, 1, NULL, ?, ?)",
            ("后端开发工程师", "后端开发工程师", "后端开发工程师岗位技能树根节点")
        ).lastrowid

        # 二级分类节点（level=2）
        cat_lang_id = conn.execute(
            "INSERT INTO skill (name, level, parent_id, job, description) VALUES (?, 2, ?, ?, ?)",
            ("编程语言", job_id, "后端开发工程师", "后端开发常用编程语言")
        ).lastrowid
        cat_frame_id = conn.execute(
            "INSERT INTO skill (name, level, parent_id, job, description) VALUES (?, 2, ?, ?, ?)",
            ("框架与工具", job_id, "后端开发工程师", "后端开发常用框架与工具")
        ).lastrowid
        cat_db_id = conn.execute(
            "INSERT INTO skill (name, level, parent_id, job, description) VALUES (?, 2, ?, ?, ?)",
            ("数据库", job_id, "后端开发工程师", "后端开发常用数据库技术")
        ).lastrowid

        # 三级叶子技能（level=3）—— 编程语言分类下
        leaf_skills = [
            # (name, parent_id, job, description)
            ("Python", cat_lang_id, "后端开发工程师", "Python 编程语言基础与进阶"),
            ("Java", cat_lang_id, "后端开发工程师", "Java 编程语言基础与进阶"),
            ("Go", cat_lang_id, "后端开发工程师", "Go 编程语言基础与进阶"),
            # 框架与工具分类下
            ("FastAPI", cat_frame_id, "后端开发工程师", "Python FastAPI Web 框架"),
            ("Django", cat_frame_id, "后端开发工程师", "Python Django Web 框架"),
            ("Git", cat_frame_id, "后端开发工程师", "Git 版本控制工具"),
            ("Docker", cat_frame_id, "后端开发工程师", "Docker 容器化部署工具"),
            # 数据库分类下
            ("SQL", cat_db_id, "后端开发工程师", "SQL 查询语言基础"),
            ("SQLite", cat_db_id, "后端开发工程师", "SQLite 轻量级嵌入式数据库"),
            ("MySQL", cat_db_id, "后端开发工程师", "MySQL 关系型数据库"),
            ("Redis", cat_db_id, "后端开发工程师", "Redis 内存键值数据库"),
        ]
        skill_id_map = {}
        for name, pid, job, desc in leaf_skills:
            sid = conn.execute(
                "INSERT INTO skill (name, level, parent_id, job, description) VALUES (?, 3, ?, ?, ?)",
                (name, pid, job, desc)
            ).lastrowid
            skill_id_map[name] = sid

        # ---- 2. 插入阶段测评试卷种子数据 ----
        # 为 FastAPI 技能配置一份阶段测评试卷
        fastapi_id = skill_id_map.get("FastAPI")
        if fastapi_id:
            # 测评题目（选择题 + 简答题）
            questions = json.dumps([
                {
                    "id": 1,
                    "type": "choice",
                    "question": "FastAPI 是基于哪个 Python ASGI 标准构建的框架？",
                    "options": ["WSGI", "ASGI", "CGI", "FastCGI"],
                    "score": 20
                },
                {
                    "id": 2,
                    "type": "choice",
                    "question": "FastAPI 中用于数据校验的库是？",
                    "options": ["marshmallow", "pydantic", "cerberus", "voluptuous"],
                    "score": 20
                },
                {
                    "id": 3,
                    "type": "choice",
                    "question": "FastAPI 中声明路径参数的正确方式是？",
                    "options": [
                        "@app.route('/users/{id}')",
                        "@app.get('/users/{id}')",
                        "@app.path('/users/{id}')",
                        "@app.param('/users/{id}')"
                    ],
                    "score": 20
                },
                {
                    "id": 4,
                    "type": "short_answer",
                    "question": "简述 FastAPI 相比 Flask 的主要优势（至少两点）。",
                    "score": 20
                },
                {
                    "id": 5,
                    "type": "short_answer",
                    "question": "FastAPI 中如何实现依赖注入？请举例说明。",
                    "score": 20
                }
            ], ensure_ascii=False)
            # 参考答案
            standard_answers = json.dumps([
                {"id": 1, "answer": "ASGI", "keywords": ["asgi"]},
                {"id": 2, "answer": "pydantic", "keywords": ["pydantic"]},
                {"id": 3, "answer": "@app.get('/users/{id}')", "keywords": ["get", "path"]},
                {"id": 4, "answer": "原生异步支持(高性能)、自动生成OpenAPI文档、基于Pydantic的类型提示数据校验、依赖注入系统",
                 "keywords": ["异步", "async", "文档", "openapi", "pydantic", "类型", "依赖注入"]},
                {"id": 5, "answer": "通过Depends函数声明依赖，FastAPI自动解析注入。例如: def get_db(): ...; @app.get('/') def index(db=Depends(get_db)): ...",
                 "keywords": ["depends", "依赖", "注入", "inject"]}
            ], ensure_ascii=False)

            conn.execute(
                "INSERT INTO phase_exam (skill_id, title, questions, standard_answers) VALUES (?, ?, ?, ?)",
                (fastapi_id, "FastAPI 阶段测评试卷", questions, standard_answers)
            )

        conn.commit()
        print(f"[数据库] 种子数据初始化完成：{len(leaf_skills)} 个叶子技能 + 1 份阶段测评试卷")

    except Exception as e:
        conn.rollback()
        print(f"[数据库] 种子数据初始化失败: {e}")
        raise
    finally:
        conn.close()


# ------------------------------------------------------------------
# 辅助函数：获取当前时间 ISO 格式字符串
# ------------------------------------------------------------------
def now_iso():
    """返回当前时间的 ISO 格式字符串，用于记录创建时间字段。"""
    return datetime.now().isoformat()