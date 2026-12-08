# -*- coding: utf-8 -*-
"""
==================================================================
 Takakou 多智能体基类
==================================================================
 定义 BaseAgent 抽象基类，采用"规则框架 + 大模型预留"双层架构。
 - 无大模型密钥时：自动走 rule_process() 规则框架逻辑
 - 有大模型密钥时：自动走 llm_process() 大模型调用逻辑
 后续接入华为大模型只需实现 llm_process 并配置密钥即可。
==================================================================
"""

from abc import ABC, abstractmethod
from typing import Any, Dict

import config


# ------------------------------------------------------------------
# 自定义异常
# ------------------------------------------------------------------
class AgentProcessError(Exception):
    """Agent 处理异常，内部异常不向上抛出至路由层。"""
    pass


# ------------------------------------------------------------------
# Agent 抽象基类
# ------------------------------------------------------------------
class BaseAgent(ABC):
    """
    多智能体抽象基类。
    所有具体Agent继承此类，实现 rule_process 与 llm_process。
    process() 方法根据 config.LLM_ENABLED 自动路由到对应实现。
    """

    def __init__(self):
        """初始化Agent，读取大模型启用状态。"""
        self.llm_enabled = config.LLM_ENABLED
        self.agent_name = self.__class__.__name__

    def process(self, *args, **kwargs) -> Any:
        """
        统一入口方法。
        根据 llm_enabled 自动选择规则框架或大模型分支。
        异常被捕获并包装为结构化结果，不向上抛出。
        """
        try:
            if self.llm_enabled:
                return self.llm_process(*args, **kwargs)
            else:
                return self.rule_process(*args, **kwargs)
        except AgentProcessError as e:
            return {"error": True, "agent": self.agent_name, "message": str(e)}
        except Exception as e:
            return {"error": True, "agent": self.agent_name, "message": f"未预期异常: {e}"}

    @abstractmethod
    def rule_process(self, *args, **kwargs) -> Any:
        """
        规则框架处理逻辑（必须实现）。
        基于规则与内置知识库完成任务，无需大模型。
        """
        pass

    def llm_process(self, *args, **kwargs) -> Any:
        """
        大模型处理逻辑（可选实现）。
        预留华为大模型 API 接入位，后续填入密钥并实现此方法即可启用。

        华为大模型 API 调用示例（伪代码）：
            import requests
            headers = {"Authorization": f"Bearer {config.LLM_API_KEY}"}
            payload = {"model": "xxx", "messages": [...], "temperature": 0.7}
            resp = requests.post(config.LLM_API_URL, json=payload, headers=headers, timeout=config.LLM_TIMEOUT)
            return resp.json()["choices"][0]["message"]["content"]
        """
        raise AgentProcessError(f"{self.agent_name} 的大模型处理逻辑尚未实现，请配置 LLM_API_KEY 并实现 llm_process 方法")