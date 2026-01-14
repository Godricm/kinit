#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : client.py
# @IDE            : PyCharm
# @desc           : LLM 客户端基类

from abc import ABC, abstractmethod
from typing import AsyncIterator, List, Dict, Any, Optional


class Message:
    """消息类"""
    def __init__(self, role: str, content: str):
        self.role = role  # user, assistant, system
        self.content = content


class LLMClient(ABC):
    """LLM 客户端基类"""
    
    def __init__(self, api_key: str, base_url: Optional[str] = None, **kwargs):
        """
        初始化客户端
        
        :param api_key: API Key
        :param base_url: Base URL（可选）
        :param kwargs: 其他配置参数
        """
        self.api_key = api_key
        self.base_url = base_url
        self.config = kwargs
    
    @abstractmethod
    async def chat_completion(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        聊天补全
        
        :param messages: 消息列表
        :param model: 模型名称
        :param temperature: 温度参数
        :param max_tokens: 最大token数
        :param stream: 是否流式返回
        :param kwargs: 其他参数
        :return: 响应迭代器（流式）或单个响应（非流式）
        """
        pass
    
    @abstractmethod
    async def completion(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        文本补全
        
        :param prompt: 提示词
        :param model: 模型名称
        :param temperature: 温度参数
        :param max_tokens: 最大token数
        :param stream: 是否流式返回
        :param kwargs: 其他参数
        :return: 响应迭代器（流式）或单个响应（非流式）
        """
        pass





