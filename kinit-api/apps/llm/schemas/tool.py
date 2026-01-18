#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : tool.py
# @IDE            : PyCharm
# @desc           : 工具Schema

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


# ==================== 工具参数 Schema ====================

class ToolParameterSchema(BaseModel):
    """工具参数定义"""
    name: str = Field(..., description="参数名称")
    type: str = Field(..., description="参数类型：string/number/integer/boolean/array/object")
    description: str = Field(..., description="参数描述")
    required: bool = Field(default=False, description="是否必填")
    default: Any = Field(default=None, description="默认值")
    enum: Optional[List[Any]] = Field(default=None, description="可选值列表")


# ==================== 工具 CRUD Schema ====================

class ToolCreate(BaseModel):
    """创建工具"""
    name: str = Field(..., min_length=1, max_length=100, description="工具名称（英文标识符）")
    label: str = Field(..., min_length=1, max_length=255, description="工具显示名称")
    description: str = Field(..., description="工具描述")
    icon: Optional[str] = Field(default=None, description="工具图标URL")
    type: str = Field(default="custom", description="工具类型：builtin/custom/api")
    category: str = Field(default="general", description="工具分类")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="工具参数定义（JSON Schema格式）")
    runtime_config: Dict[str, Any] = Field(default_factory=dict, description="运行时配置")
    is_enabled: bool = Field(default=True, description="是否启用")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "my_tool",
                "label": "我的工具",
                "description": "这是一个自定义工具",
                "category": "utility",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "input": {
                            "type": "string",
                            "description": "输入内容"
                        }
                    },
                    "required": ["input"]
                },
                "runtime_config": {
                    "api_endpoint": "https://api.example.com/tool",
                    "timeout": 30
                }
            }
        }


class ToolUpdate(BaseModel):
    """更新工具"""
    label: Optional[str] = Field(default=None, max_length=255, description="工具显示名称")
    description: Optional[str] = Field(default=None, description="工具描述")
    icon: Optional[str] = Field(default=None, description="工具图标URL")
    category: Optional[str] = Field(default=None, description="工具分类")
    parameters: Optional[Dict[str, Any]] = Field(default=None, description="工具参数定义")
    runtime_config: Optional[Dict[str, Any]] = Field(default=None, description="运行时配置")
    is_enabled: Optional[bool] = Field(default=None, description="是否启用")


class ToolOut(BaseModel):
    """工具输出"""
    id: int
    name: str
    label: str
    description: str
    icon: Optional[str] = None
    type: str
    category: str
    parameters: Dict[str, Any]
    runtime_config: Dict[str, Any]
    is_builtin: bool
    is_enabled: bool
    created_by: Optional[int] = None
    create_datetime: Optional[datetime] = None
    update_datetime: Optional[datetime] = None

    class Config:
        from_attributes = True


class ToolSimpleOut(BaseModel):
    """工具简单输出"""
    id: int
    name: str
    label: str
    description: str
    icon: Optional[str] = None
    category: str
    is_builtin: bool
    is_enabled: bool

    class Config:
        from_attributes = True


# ==================== 应用工具关联 Schema ====================

class AppToolCreate(BaseModel):
    """为应用添加工具"""
    tool_id: int = Field(..., description="工具ID")
    config_override: Dict[str, Any] = Field(default_factory=dict, description="配置覆盖")
    priority: int = Field(default=0, description="优先级")


class AppToolUpdate(BaseModel):
    """更新应用工具配置"""
    config_override: Optional[Dict[str, Any]] = Field(default=None, description="配置覆盖")
    is_enabled: Optional[bool] = Field(default=None, description="是否启用")
    priority: Optional[int] = Field(default=None, description="优先级")


class AppToolOut(BaseModel):
    """应用工具关联输出"""
    id: int
    app_id: int
    tool_id: int
    config_override: Dict[str, Any]
    is_enabled: bool
    priority: int
    tool: Optional[ToolSimpleOut] = None

    class Config:
        from_attributes = True


class AppToolBatchSet(BaseModel):
    """批量设置应用工具"""
    tool_ids: List[int] = Field(..., description="工具ID列表")


# ==================== 工具测试 Schema ====================

class ToolTestRequest(BaseModel):
    """工具测试请求"""
    tool_name: str = Field(..., description="工具名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="工具参数")


class ToolTestResponse(BaseModel):
    """工具测试响应"""
    success: bool
    output: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    latency_ms: float


# ==================== 工具定义 Schema ====================

class ToolDefinitionOut(BaseModel):
    """工具定义输出（用于LLM）"""
    name: str
    label: str
    description: str
    category: str
    parameters: Dict[str, Any]

    class Config:
        from_attributes = True


class OpenAIFunctionOut(BaseModel):
    """OpenAI Function 格式输出"""
    type: str = "function"
    function: Dict[str, Any]

