#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/10
# @File           : model.py
# @IDE            : PyCharm
# @desc           : LLM模型 Schema

from pydantic import BaseModel, Field, ConfigDict
from core.data_types import DatetimeStr


class LLMModelBase(BaseModel):
    """模型基础模型"""
    model_id: str = Field(..., description="模型ID，如：gpt-4, claude-3-sonnet")
    model_name: str = Field(..., description="模型显示名称")
    model_type: str = Field(..., description="模型类型：text/embedding/rerank/audio/video/image/speech/tts")
    tags: list[str] | None = Field(None, description="能力标签：[\"multimodal\", \"vision\", \"function-calling\", \"recommended\"]")
    capabilities: dict | None = Field(None, description="能力配置（JSON格式）")
    config: dict | None = Field(None, description="模型特定配置（JSON格式）")
    is_enabled: bool = Field(True, description="是否启用")


class LLMModelIn(LLMModelBase):
    """创建模型"""
    provider_id: int = Field(..., description="提供商ID")


class LLMModelUpdate(BaseModel):
    """更新模型"""
    model_name: str | None = None
    model_type: str | None = None
    tags: list[str] | None = None
    capabilities: dict | None = None
    config: dict | None = None
    is_enabled: bool | None = None


class LLMModelOut(LLMModelBase):
    """模型输出"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: int
    provider_id: int
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr



