# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 笔记总结Agent（NoteAgent）
==================================================================
 接收用户笔记原文，调用大模型或规则框架生成摘要与核心知识点清单。
 继承 BaseAgent 双层架构：无大模型密钥时走规则框架，有大模型密钥时走大模型。
==================================================================
"""

import re
from typing import Dict, Any, List
from collections import Counter
from agents.base_agent import BaseAgent


class NoteAgent(BaseAgent):
    """
    笔记总结Agent：生成笔记摘要与核心知识点清单。
    规则框架：基于句子分割与关键词频率提取。
    大模型预留：llm_process 留空，后续接入华为大模型。
    """

    # 中文停用词表（高频但无实际语义的词汇，提取知识点时过滤）
    _STOP_WORDS = {
        "的", "了", "是", "在", "我", "有", "和", "就", "不", "人", "都", "一", "一个",
        "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好",
        "自己", "这", "那", "它", "他", "她", "们", "把", "被", "让", "使", "给", "对",
        "为", "以", "及", "等", "但", "而", "与", "或", "如果", "因为", "所以", "虽然",
        "但是", "然后", "不过", "可以", "需要", "应该", "可能", "已经", "正在", "这样",
        "那样", "什么", "怎么", "为什么", "哪里", "哪个", "怎样", "如下", "例如", "比如",
        "即", "则", "其", "之", "于", "中", "后", "前", "下", "内", "外", "间", "时",
    }

    # 技术关键词加权（识别技术术语提升知识点提取质量）
    _TECH_KEYWORDS = {
        "python", "fastapi", "uvicorn", "pydantic", "sql", "sqlite", "mysql", "redis",
        "docker", "git", "java", "go", "django", "flask", "api", "rest", "json",
        "async", "await", "函数", "类", "对象", "模块", "接口", "路由", "中间件",
        "数据库", "查询", "索引", "事务", "缓存", "异步", "并发", "线程", "进程",
        "框架", "依赖", "注入", "校验", "异常", "处理", "请求", "响应", "服务",
        "前端", "后端", "全栈", "部署", "打包", "配置", "环境", "版本", "分支",
    }

    def rule_process(self, raw_text: str) -> Dict[str, Any]:
        """
        规则框架处理：基于句子分割与关键词频率生成摘要与知识点清单。
        :param raw_text: 笔记原文
        :return: {summary, key_points} 摘要与核心知识点列表
        """
        # 生成摘要
        summary = self._generate_summary(raw_text)
        # 提取核心知识点
        key_points = self._extract_key_points(raw_text)

        return {
            "summary": summary,
            "key_points": key_points,
        }

    def _generate_summary(self, text: str) -> str:
        """
        生成摘要：提取前2-3个关键句子，限制在200字以内。
        策略：按句号/问号/叹号/换行分割句子，选取前几句。
        """
        # 按标点符号分割句子
        sentences = re.split(r'[。！？\n.!?]', text)
        # 过滤空句子并去除首尾空白
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return text[:200]

        # 选取前2-3个句子作为摘要（根据句子长度调整）
        summary_parts = []
        total_len = 0
        for s in sentences[:5]:  # 最多看前5句
            if total_len + len(s) > 200:
                # 截断当前句子
                remaining = 200 - total_len
                if remaining > 20:
                    summary_parts.append(s[:remaining])
                break
            summary_parts.append(s)
            total_len += len(s)
            if len(summary_parts) >= 3:  # 最多3句
                break

        summary = "。".join(summary_parts)
        if not summary.endswith(("。", "！", "？", ".", "!", "?")):
            summary += "。"
        return summary

    def _extract_key_points(self, text: str) -> List[str]:
        """
        提取核心知识点：基于词频统计与技术关键词加权。
        返回1-10条知识点，每条为关键短语。
        """
        # 中文分词（简易版：按2-4字滑窗提取候选词组）
        words = []
        # 移除标点和空白
        clean_text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9_\s]', ' ', text)

        # 提取英文单词
        en_words = re.findall(r'[a-zA-Z_][a-zA-Z0-9_]{1,20}', clean_text.lower())
        words.extend(en_words)

        # 提取中文2-4字词组
        cn_chars = re.findall(r'[\u4e00-\u9fa5]+', clean_text)
        for segment in cn_chars:
            for size in (2, 3, 4):
                for i in range(len(segment) - size + 1):
                    candidate = segment[i:i + size]
                    if not any(w in candidate for w in self._STOP_WORDS if len(w) == size):
                        words.append(candidate)

        # 词频统计
        counter = Counter(words)

        # 过滤停用词与单字符
        filtered = []
        for word, count in counter.most_common(50):
            # 跳过停用词
            if word in self._STOP_WORDS:
                continue
            # 跳过单字符（中文）
            if len(word) < 2:
                continue
            # 技术关键词加权：出现1次也保留
            is_tech = word.lower() in self._TECH_KEYWORDS
            if count >= 2 or is_tech:
                filtered.append((word, count, is_tech))

        # 按频率与技术加权排序
        filtered.sort(key=lambda x: (x[2], x[1]), reverse=True)

        # 去重与合并相似知识点
        key_points = []
        seen = set()
        for word, count, is_tech in filtered:
            word_lower = word.lower()
            # 检查是否与已选知识点重复
            if word_lower in seen:
                continue
            # 检查是否是已选知识点的子串
            is_sub = any(word_lower in kp.lower() for kp in key_points)
            if is_sub:
                continue
            seen.add(word_lower)
            key_points.append(word)
            if len(key_points) >= 10:
                break

        # 如果知识点不足，补充句子关键词
        if len(key_points) < 3:
            sentences = re.split(r'[。！？\n.!?]', text)
            sentences = [s.strip() for s in sentences if s.strip()]
            for s in sentences:
                if len(key_points) >= 5:
                    break
                # 取句子前10字作为知识点
                short = s[:15]
                if short and short not in key_points:
                    key_points.append(short)

        # 确保至少有1条知识点
        if not key_points:
            key_points = [text[:20].strip() or "笔记内容"]

        return key_points[:10]

    def llm_process(self, raw_text: str) -> Dict[str, Any]:
        """
        大模型处理：将笔记原文发送给华为大模型生成更精准的摘要与知识点。
        预留华为大模型 API 接入位。

        华为大模型调用示例：
            import requests
            prompt = f"请对以下学习笔记进行总结，提取摘要和核心知识点：\n\n{raw_text}"
            headers = {"Authorization": f"Bearer {config.LLM_API_KEY}"}
            payload = {"model": "xxx", "messages": [{"role":"user","content":prompt}], "temperature": 0.3}
            resp = requests.post(config.LLM_API_URL, json=payload, headers=headers, timeout=config.LLM_TIMEOUT)
            result = parse_llm_response(resp.json())
            return {"summary": result["summary"], "key_points": result["key_points"]}
        """
        return super().llm_process(raw_text)