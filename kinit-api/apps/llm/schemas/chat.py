#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : chat.py
# @IDE            : PyCharm
# @desc           : 对话请求 Schema

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class ChatMessage(BaseModel):
    """聊天消息"""
    role: str  # user, assistant, system
    content: str


class ChatRequest(BaseModel):
    """聊天请求"""
    conversation_id: Optional[int] = None  # 如果为空，创建新对话
    app_id: int
    message: str
    system_prompt: Optional[str] = None
    stream: bool = True
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None


class ChatResponse(BaseModel):
    """聊天响应（非流式）"""
    conversation_id: int
    message_id: int
    content: str
    finish_reason: str
    token_count: int | None = None





