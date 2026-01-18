#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/07
# @File           : provider.py
# @IDE            : PyCharm
# @desc           : 模型提供商 Schema

from pydantic import BaseModel, ConfigDict, Field
from core.data_types import DatetimeStr


class ProviderConfig(BaseModel):
    """提供商配置（明文，用于输入）"""
    api_key: str | None = Field(None, description="API Key")
    base_url: str | None = Field(None, description="Base URL")
    organization_id: str | None = Field(None, description="Organization ID (可选)")
    # 其他配置字段可以根据不同提供商扩展


class LLMProviderBase(BaseModel):
    """提供商基础模型"""
    name: str = Field(..., description="提供商名称")
    type: str = Field(..., description="提供商类型：openai/anthropic/custom")
    icon: str | None = Field(None, description="图标URL")
    description: str | None = Field(None, description="描述")
    config: ProviderConfig | None = Field(None, description="配置信息（明文，用于输入输出）")


class LLMProviderIn(LLMProviderBase):
    """创建提供商"""
    pass


class LLMProviderUpdate(BaseModel):
    """更新提供商"""
    name: str | None = None
    type: str | None = None
    icon: str | None = None
    description: str | None = None
    config: ProviderConfig | None = None
    is_valid: bool | None = None


class LLMProviderSimpleOut(LLMProviderBase):
    """提供商简单输出（不包含敏感信息）"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    
    id: int
    is_valid: bool
    created_by: int
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr


class LLMProviderOut(LLMProviderSimpleOut):
    """提供商完整输出（包含配置信息）"""
    pass










