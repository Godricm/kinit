#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : app.py
# @IDE            : PyCharm
# @desc           : LLM应用 Schema

from pydantic import BaseModel, ConfigDict, Field
from core.data_types import DatetimeStr
from typing import Any


class LLMAppConfig(BaseModel):
    """应用配置（JSON格式）"""
    model_config = ConfigDict(protected_namespaces=())
    
    provider_id: int | None = Field(None, description="提供商ID")
    model_id: str | None = Field(None, description="模型ID")
    temperature: float | None = Field(None, description="温度参数")
    max_tokens: int | None = Field(None, description="最大token数")
    # 其他配置字段可以根据不同模式扩展


class LLMAppBase(BaseModel):
    """应用基础模型"""
    name: str = Field(..., description="应用名称")
    description: str | None = Field(None, description="应用描述")
    icon: str | None = Field(None, description="图标URL")
    mode: str = Field(..., description="应用模式：chat/completion/agent/workflow")
    config: LLMAppConfig | dict | None = Field(None, description="应用配置（JSON格式）")
    status: str | None = Field("draft", description="应用状态：draft/published/archived")
    is_public: bool | None = Field(False, description="是否公开")


class LLMAppIn(LLMAppBase):
    """创建应用"""
    pass


class LLMAppUpdate(BaseModel):
    """更新应用"""
    name: str | None = None
    description: str | None = None
    icon: str | None = None
    mode: str | None = None
    config: LLMAppConfig | dict | None = None
    status: str | None = None
    is_public: bool | None = None


class LLMAppSimpleOut(LLMAppBase):
    """应用简单输出"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    status: str
    is_public: bool
    created_by: int
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr


class LLMAppOut(LLMAppSimpleOut):
    """应用完整输出"""
    pass

