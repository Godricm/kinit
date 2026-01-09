#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : conversation.py
# @IDE            : PyCharm
# @desc           : 对话 Schema

from pydantic import BaseModel, ConfigDict
from core.data_types import DatetimeStr
from typing import List, Optional


class ConversationBase(BaseModel):
    """对话基础模型"""
    app_id: int
    title: str


class ConversationIn(ConversationBase):
    """创建对话"""
    pass


class ConversationUpdate(BaseModel):
    """更新对话"""
    title: str | None = None


class ConversationSimpleOut(ConversationBase):
    """对话简单输出"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    user_id: int
    last_message_id: int | None
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr


class ConversationOut(ConversationSimpleOut):
    """对话完整输出"""
    message_count: int | None = 0


class MessageBase(BaseModel):
    """消息基础模型"""
    conversation_id: int
    role: str
    content: str
    meta_info: dict | None = None


class MessageIn(MessageBase):
    """创建消息"""
    pass


class MessageOut(MessageBase):
    """消息输出"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    token_count: int | None
    model: str | None
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr

