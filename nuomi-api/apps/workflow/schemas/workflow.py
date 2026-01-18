#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow.py
# @IDE            : PyCharm
# @desc           : 工作流 Schemas

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class WorkflowCreate(BaseModel):
    """创建工作流"""
    name: str = Field(..., min_length=1, max_length=255, description="工作流名称")
    description: Optional[str] = Field(None, description="工作流描述")
    icon: Optional[str] = Field(None, description="图标")
    draft_graph: Optional[Dict[str, Any]] = Field(None, description="初始图结构")
    environment_vars: Optional[Dict[str, Any]] = Field(None, description="环境变量")
    features: Optional[Dict[str, Any]] = Field(None, description="特性配置")


class WorkflowUpdate(BaseModel):
    """更新工作流"""
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="工作流名称")
    description: Optional[str] = Field(None, description="工作流描述")
    icon: Optional[str] = Field(None, description="图标")
    draft_graph: Optional[Dict[str, Any]] = Field(None, description="草稿图结构")
    environment_vars: Optional[Dict[str, Any]] = Field(None, description="环境变量")
    features: Optional[Dict[str, Any]] = Field(None, description="特性配置")


class WorkflowPublish(BaseModel):
    """发布工作流"""
    change_message: Optional[str] = Field(None, max_length=500, description="版本说明")


class WorkflowVersionOut(BaseModel):
    """版本输出"""
    id: int
    version: int
    change_message: Optional[str]
    created_by: int
    created_at: datetime
    is_current: bool
    
    class Config:
        from_attributes = True


class WorkflowOut(BaseModel):
    """工作流详情输出"""
    id: int
    uuid: str
    name: str
    description: Optional[str]
    icon: Optional[str]
    status: str
    current_version: int
    draft_graph: Optional[Dict[str, Any]]
    environment_vars: Optional[Dict[str, Any]]
    features: Optional[Dict[str, Any]]
    created_by: int
    create_datetime: datetime
    update_datetime: datetime
    
    class Config:
        from_attributes = True


class WorkflowListOut(BaseModel):
    """工作流列表输出"""
    id: int
    uuid: str
    name: str
    description: Optional[str]
    icon: Optional[str]
    status: str
    current_version: int
    created_by: int
    create_datetime: datetime
    update_datetime: datetime
    
    class Config:
        from_attributes = True

