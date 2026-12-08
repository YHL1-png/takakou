# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 数据模型与操作函数模块
==================================================================
 为 9 张表各定义数据类，并实现全部增删改查操作函数。
 全部使用参数化查询（? 占位符）防止 SQL 注入。
 复杂结构化数据以 JSON 字符串存入 TEXT 字段，提供 to_json/from_json 辅助函数。
==================================================================
"""

import json
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any

import database


# ------------------------------------------------------------------
# JSON 序列化辅助函数
# ------------------------------------------------------------------
def to_json(obj: Any) -> str:
    """将 Python 对象序列化为 JSON 字符串，用于存入 TEXT 字段。"""
    return json.dumps(obj, ensure_ascii=False)


def from_json(text: Optional[str]) -> Any:
    """将 JSON 字符串反序列化为 Python 对象，空值返回 None。"""
    if text is None or text == "":
        return None
    return json.loads(text)


def row_to_dict(row) -> Optional[Dict]:
    """将 sqlite3.Row 转换为普通字典，None 返回 None。"""
    if row is None:
        return None
    return dict(row)


# ==================================================================
# 数据类定义（9 张表各一个）
# ==================================================================

@dataclass
class User:
    """用户表数据类"""
    id: Optional[int] = None
    account: str = ""
    password: str = ""
    nickname: Optional[str] = None
    created_at: str = ""


@dataclass
class UserProfile:
    """用户画像表数据类"""
    id: Optional[int] = None
    user_id: int = 0
    ability: Optional[str] = None       # JSON: 能力维度
    career: Optional[str] = None        # JSON: 职业维度
    personality: Optional[str] = None   # JSON: 性格维度
    skill_gaps: Optional[str] = None    # JSON: 技能短板
    profile_data: Optional[str] = None  # JSON: 完整画像
    updated_at: Optional[str] = None


@dataclass
class AssessmentRecord:
    """测评记录表数据类"""
    id: Optional[int] = None
    user_id: int = 0
    answers: str = ""        # JSON: 测评答卷
    score: Optional[float] = None
    created_at: str = ""


@dataclass
class Skill:
    """岗位技能表数据类"""
    id: Optional[int] = None
    name: str = ""
    level: int = 0           # 1=岗位根, 2=分类, 3=叶子
    parent_id: Optional[int] = None
    job: Optional[str] = None
    description: Optional[str] = None


@dataclass
class UserSkill:
    """用户技能掌握表数据类"""
    id: Optional[int] = None
    user_id: int = 0
    skill_id: int = 0
    status: str = "未学习"    # 未学习/学习中/已掌握
    progress: int = 0         # 0-100


@dataclass
class LearningTask:
    """学习任务表数据类"""
    id: Optional[int] = None
    user_id: int = 0
    skill_id: Optional[int] = None
    content: str = ""
    resource_url: Optional[str] = None
    status: str = "未完成"     # 未完成/已完成
    progress: int = 0
    order_num: int = 0
    created_at: Optional[str] = None


@dataclass
class LearningLog:
    """学习记录表数据类"""
    id: Optional[int] = None
    user_id: int = 0
    content: Optional[str] = None
    created_at: str = ""


@dataclass
class PhaseExam:
    """阶段测评表数据类"""
    id: Optional[int] = None
    skill_id: Optional[int] = None
    title: Optional[str] = None
    questions: str = ""           # JSON: 题目
    standard_answers: str = ""    # JSON: 参考答案


@dataclass
class ExamResult:
    """测评结果表数据类"""
    id: Optional[int] = None
    user_id: int = 0
    exam_id: int = 0
    answers: Optional[str] = None     # JSON: 用户答卷
    score: Optional[float] = None
    mastery: Optional[str] = None     # JSON: 掌握情况
    report_text: Optional[str] = None
    created_at: str = ""


# ==================================================================
# CRUD 操作函数
# ==================================================================

# ------------------------------------------------------------------
# 用户表操作
# ------------------------------------------------------------------
def create_user(account: str, password: str, nickname: str = None) -> Dict:
    """
    创建新用户。
    :param account: 登录账号
    :param password: 已加密的密码
    :param nickname: 昵称（可选）
    :return: 新用户信息字典
    """
    conn = database.get_connection()
    try:
        created_at = database.now_iso()
        cursor = conn.execute(
            "INSERT INTO users (account, password, nickname, created_at) VALUES (?, ?, ?, ?)",
            (account, password, nickname or account, created_at)
        )
        conn.commit()
        return row_to_dict(conn.execute(
            "SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)
        ).fetchone())
    finally:
        conn.close()


def get_user_by_account(account: str) -> Optional[Dict]:
    """根据账号查询用户，用于登录与账号唯一性校验。"""
    conn = database.get_connection()
    try:
        return row_to_dict(conn.execute(
            "SELECT * FROM users WHERE account = ?", (account,)
        ).fetchone())
    finally:
        conn.close()


def get_user_by_id(user_id: int) -> Optional[Dict]:
    """根据用户ID查询用户信息。"""
    conn = database.get_connection()
    try:
        return row_to_dict(conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone())
    finally:
        conn.close()


def update_nickname(user_id: int, nickname: str) -> bool:
    """更新用户昵称，返回是否成功。"""
    conn = database.get_connection()
    try:
        conn.execute("UPDATE users SET nickname = ? WHERE id = ?", (nickname, user_id))
        conn.commit()
        return conn.total_changes > 0
    finally:
        conn.close()


# ------------------------------------------------------------------
# 用户画像表操作
# ------------------------------------------------------------------
def upsert_profile(user_id: int, ability: str, career: str, personality: str,
                   skill_gaps: str, profile_data: str) -> Dict:
    """
    新增或更新用户画像（upsert 语义）。
    若该用户已有画像则更新，否则新增。
    :return: 画像记录字典
    """
    conn = database.get_connection()
    try:
        updated_at = database.now_iso()
        existing = conn.execute(
            "SELECT id FROM user_profile WHERE user_id = ?", (user_id,)
        ).fetchone()
        if existing:
            conn.execute(
                """UPDATE user_profile SET ability=?, career=?, personality=?,
                   skill_gaps=?, profile_data=?, updated_at=? WHERE user_id=?""",
                (ability, career, personality, skill_gaps, profile_data, updated_at, user_id)
            )
            profile_id = existing["id"]
        else:
            cursor = conn.execute(
                """INSERT INTO user_profile (user_id, ability, career, personality,
                   skill_gaps, profile_data, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_id, ability, career, personality, skill_gaps, profile_data, updated_at)
            )
            profile_id = cursor.lastrowid
        conn.commit()
        return row_to_dict(conn.execute(
            "SELECT * FROM user_profile WHERE id = ?", (profile_id,)
        ).fetchone())
    finally:
        conn.close()


def get_profile_by_user(user_id: int) -> Optional[Dict]:
    """根据用户ID查询画像，不存在返回 None。"""
    conn = database.get_connection()
    try:
        return row_to_dict(conn.execute(
            "SELECT * FROM user_profile WHERE user_id = ?", (user_id,)
        ).fetchone())
    finally:
        conn.close()


# ------------------------------------------------------------------
# 测评记录表操作
# ------------------------------------------------------------------
def create_assessment_record(user_id: int, answers: str, score: float = None) -> Dict:
    """创建一条测评记录。"""
    conn = database.get_connection()
    try:
        created_at = database.now_iso()
        cursor = conn.execute(
            "INSERT INTO assessment_record (user_id, answers, score, created_at) VALUES (?, ?, ?, ?)",
            (user_id, answers, score, created_at)
        )
        conn.commit()
        return row_to_dict(conn.execute(
            "SELECT * FROM assessment_record WHERE id = ?", (cursor.lastrowid,)
        ).fetchone())
    finally:
        conn.close()


# ------------------------------------------------------------------
# 岗位技能表操作
# ------------------------------------------------------------------
def get_all_skills() -> List[Dict]:
    """查询全部技能记录，按层级与ID排序。"""
    conn = database.get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM skill ORDER BY level, id"
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def get_skill_by_id(skill_id: int) -> Optional[Dict]:
    """根据技能ID查询技能详情。"""
    conn = database.get_connection()
    try:
        return row_to_dict(conn.execute(
            "SELECT * FROM skill WHERE id = ?", (skill_id,)
        ).fetchone())
    finally:
        conn.close()


def get_skills_by_job(job: str) -> List[Dict]:
    """根据岗位名称查询该岗位下全部技能。"""
    conn = database.get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM skill WHERE job = ? ORDER BY level, id", (job,)
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


# ------------------------------------------------------------------
# 用户技能掌握表操作
# ------------------------------------------------------------------
def get_user_skills(user_id: int) -> List[Dict]:
    """查询用户全部技能掌握记录。"""
    conn = database.get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM user_skill WHERE user_id = ?", (user_id,)
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def upsert_user_skill(user_id: int, skill_id: int, status: str, progress: int) -> Dict:
    """
    新增或更新用户技能掌握状态（upsert 语义）。
    :param status: 未学习/学习中/已掌握
    :param progress: 0-100
    """
    conn = database.get_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM user_skill WHERE user_id = ? AND skill_id = ?",
            (user_id, skill_id)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE user_skill SET status = ?, progress = ? WHERE id = ?",
                (status, progress, existing["id"])
            )
            record_id = existing["id"]
        else:
            cursor = conn.execute(
                "INSERT INTO user_skill (user_id, skill_id, status, progress) VALUES (?, ?, ?, ?)",
                (user_id, skill_id, status, progress)
            )
            record_id = cursor.lastrowid
        conn.commit()
        return row_to_dict(conn.execute(
            "SELECT * FROM user_skill WHERE id = ?", (record_id,)
        ).fetchone())
    finally:
        conn.close()


# ------------------------------------------------------------------
# 学习任务表操作
# ------------------------------------------------------------------
def create_tasks_batch(user_id: int, tasks: List[Dict]) -> List[Dict]:
    """
    批量创建学习任务。
    :param tasks: 任务字典列表，每项含 skill_id, content, resource_url, order_num
    :return: 创建后的任务列表
    """
    conn = database.get_connection()
    try:
        created_at = database.now_iso()
        result_ids = []
        for t in tasks:
            cursor = conn.execute(
                """INSERT INTO learning_task (user_id, skill_id, content, resource_url,
                   status, progress, order_num, created_at)
                   VALUES (?, ?, ?, ?, '未完成', 0, ?, ?)""",
                (user_id, t.get("skill_id"), t["content"], t.get("resource_url"),
                 t.get("order_num", 0), created_at)
            )
            result_ids.append(cursor.lastrowid)
        conn.commit()
        rows = conn.execute(
            f"SELECT * FROM learning_task WHERE id IN ({','.join('?' * len(result_ids))})",
            result_ids
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def get_tasks_by_user(user_id: int) -> List[Dict]:
    """查询用户全部学习任务，按排序序号排列。"""
    conn = database.get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM learning_task WHERE user_id = ? ORDER BY order_num, id",
            (user_id,)
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def update_task_status(task_id: int, status: str, progress: int) -> bool:
    """更新学习任务状态与进度，返回是否成功。"""
    conn = database.get_connection()
    try:
        conn.execute(
            "UPDATE learning_task SET status = ?, progress = ? WHERE id = ?",
            (status, progress, task_id)
        )
        conn.commit()
        return conn.total_changes > 0
    finally:
        conn.close()


def get_task_by_id(task_id: int) -> Optional[Dict]:
    """根据任务ID查询单个任务。"""
    conn = database.get_connection()
    try:
        return row_to_dict(conn.execute(
            "SELECT * FROM learning_task WHERE id = ?", (task_id,)
        ).fetchone())
    finally:
        conn.close()


# ------------------------------------------------------------------
# 学习记录表操作
# ------------------------------------------------------------------
def create_log(user_id: int, content: str) -> Dict:
    """创建一条学习记录日志。"""
    conn = database.get_connection()
    try:
        created_at = database.now_iso()
        cursor = conn.execute(
            "INSERT INTO learning_log (user_id, content, created_at) VALUES (?, ?, ?)",
            (user_id, content, created_at)
        )
        conn.commit()
        return row_to_dict(conn.execute(
            "SELECT * FROM learning_log WHERE id = ?", (cursor.lastrowid,)
        ).fetchone())
    finally:
        conn.close()


def get_logs_by_user(user_id: int) -> List[Dict]:
    """查询用户全部学习记录，按时间倒序。"""
    conn = database.get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM learning_log WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


# ------------------------------------------------------------------
# 阶段测评表操作
# ------------------------------------------------------------------
def get_exam_by_skill(skill_id: int) -> Optional[Dict]:
    """根据技能ID查询阶段测评试卷。"""
    conn = database.get_connection()
    try:
        return row_to_dict(conn.execute(
            "SELECT * FROM phase_exam WHERE skill_id = ?", (skill_id,)
        ).fetchone())
    finally:
        conn.close()


def get_exam_by_id(exam_id: int) -> Optional[Dict]:
    """根据试卷ID查询阶段测评试卷。"""
    conn = database.get_connection()
    try:
        return row_to_dict(conn.execute(
            "SELECT * FROM phase_exam WHERE id = ?", (exam_id,)
        ).fetchone())
    finally:
        conn.close()


# ------------------------------------------------------------------
# 测评结果表操作
# ------------------------------------------------------------------
def create_exam_result(user_id: int, exam_id: int, answers: str,
                       score: float, mastery: str, report_text: str) -> Dict:
    """创建一条测评结果记录。"""
    conn = database.get_connection()
    try:
        created_at = database.now_iso()
        cursor = conn.execute(
            """INSERT INTO exam_result (user_id, exam_id, answers, score, mastery, report_text, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, exam_id, answers, score, mastery, report_text, created_at)
        )
        conn.commit()
        return row_to_dict(conn.execute(
            "SELECT * FROM exam_result WHERE id = ?", (cursor.lastrowid,)
        ).fetchone())
    finally:
        conn.close()


def get_latest_result_by_user(user_id: int) -> Optional[Dict]:
    """查询用户最近一次测评结果。"""
    conn = database.get_connection()
    try:
        return row_to_dict(conn.execute(
            "SELECT * FROM exam_result WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            (user_id,)
        ).fetchone())
    finally:
        conn.close()

# ==================================================================
# 学习笔记表操作（学习笔记AI总结功能）
# ==================================================================

@dataclass
class Note:
    """学习笔记表数据类"""
    id: Optional[int] = None
    user_id: int = 0
    raw_text: str = ""           # 笔记原文
    summary: str = ""            # AI生成的摘要
    key_points: str = ""         # 核心知识点清单（JSON字符串）
    created_at: str = ""


def create_note(user_id: int, raw_text: str, summary: str, key_points: list) -> Dict:
    """
    创建一条学习笔记记录。
    :param user_id: 用户ID
    :param raw_text: 笔记原文
    :param summary: AI生成的摘要
    :param key_points: 核心知识点列表（将被序列化为JSON字符串存储）
    :return: 新建笔记记录字典
    """
    conn = database.get_connection()
    try:
        created_at = database.now_iso()
        key_points_json = to_json(key_points)
        cursor = conn.execute(
            """INSERT INTO notes (user_id, raw_text, summary, key_points, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, raw_text, summary, key_points_json, created_at)
        )
        conn.commit()
        note = row_to_dict(conn.execute(
            "SELECT * FROM notes WHERE id = ?", (cursor.lastrowid,)
        ).fetchone())
        # 反序列化 key_points 为列表返回
        if note:
            note["key_points"] = from_json(note["key_points"])
        return note
    finally:
        conn.close()


def get_note_by_id(note_id: int) -> Optional[Dict]:
    """
    根据笔记ID查询单条笔记详情。
    :return: 笔记字典（key_points已反序列化为列表），不存在返回None
    """
    conn = database.get_connection()
    try:
        note = row_to_dict(conn.execute(
            "SELECT * FROM notes WHERE id = ?", (note_id,)
        ).fetchone())
        if note:
            note["key_points"] = from_json(note["key_points"])
        return note
    finally:
        conn.close()


def get_notes_by_user(user_id: int, page: int = 1, size: int = 10) -> List[Dict]:
    """
    分页查询用户笔记列表，按创建时间倒序。
    :param page: 页码（从1开始）
    :param size: 每页条数
    :return: 笔记列表，每条含摘要预览（前100字符）与知识点数量
    """
    conn = database.get_connection()
    try:
        offset = (page - 1) * size
        rows = conn.execute(
            """SELECT id, user_id, raw_text, summary, key_points, created_at
               FROM notes WHERE user_id = ?
               ORDER BY created_at DESC LIMIT ? OFFSET ?""",
            (user_id, size, offset)
        ).fetchall()
        result = []
        for r in rows:
            item = row_to_dict(r)
            # 摘要预览：前100字符
            item["summary_preview"] = item["summary"][:100] + ("..." if len(item["summary"]) > 100 else "")
            # 知识点数量
            kp = from_json(item["key_points"])
            item["key_points_count"] = len(kp) if kp else 0
            # 原文预览
            item["raw_text_preview"] = item["raw_text"][:100] + ("..." if len(item["raw_text"]) > 100 else "")
            result.append(item)
        return result
    finally:
        conn.close()


def count_notes_by_user(user_id: int) -> int:
    """查询用户笔记总数。"""
    conn = database.get_connection()
    try:
        return conn.execute(
            "SELECT COUNT(*) as c FROM notes WHERE user_id = ?", (user_id,)
        ).fetchone()["c"]
    finally:
        conn.close()


def delete_note(note_id: int) -> int:
    """
    删除笔记（物理删除）。
    :return: 影响行数（0表示笔记不存在，1表示删除成功）
    """
    conn = database.get_connection()
    try:
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        conn.commit()
        return conn.total_changes
    finally:
        conn.close()