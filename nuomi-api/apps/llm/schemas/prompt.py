#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : prompt.py
# @IDE            : PyCharm
# @desc           : 提示词模板 Schema

from pydantic import BaseModel, ConfigDict, Field
from core.data_types import DatetimeStr
from typing import Any, List


class PromptTemplateBase(BaseModel):
    """提示词模板基础模型 - 完全独立，不关联应用"""
    name: str = Field(..., description="模板名称")
    content: str = Field(..., description="Prompt内容")
    variables: List[str] | None = Field(None, description="变量列表")
    is_system: bool | None = Field(False, description="是否系统提示词")


class PromptTemplateIn(PromptTemplateBase):
    """创建提示词模板"""
    pass


class PromptTemplateUpdate(BaseModel):
    """更新提示词模板"""
    name: str | None = None
    content: str | None = None
    variables: List[str] | None = None
    is_system: bool | None = None


class PromptTemplateSimpleOut(BaseModel):
    """提示词模板简单输出"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str
    content: str
    variables: List[str] | None
    is_system: bool
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr


class PromptTemplateOut(PromptTemplateSimpleOut):
    """提示词模板完整输出"""
    pass


class PromptTestRequest(BaseModel):
    """Prompt 测试请求"""
    content: str = Field(..., description="Prompt 内容")
    variables: dict[str, Any] = Field(default_factory=dict, description="变量值字典")


class PromptTestResponse(BaseModel):
    """Prompt 测试响应"""
    rendered_content: str = Field(..., description="渲染后的内容")
    variables: List[str] = Field(..., description="提取的变量列表")
    missing_variables: List[str] = Field(default_factory=list, description="缺失的变量列表")




