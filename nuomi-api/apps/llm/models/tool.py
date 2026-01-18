#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : tool.py
# @IDE            : PyCharm
# @desc           : 工具模型

from typing import Optional, List, TYPE_CHECKING
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Boolean, Integer, ForeignKey, Index, JSON, Text
from db.db_base import BaseModel

if TYPE_CHECKING:
    from .app import LLMApp


class Tool(BaseModel):
    """
    工具定义表
    存储系统内置工具和用户自定义工具的元信息
    """
    __tablename__ = "llm_tools"
    __table_args__ = (
        Index('idx_llm_tools_type', 'type'),
        Index('idx_llm_tools_category', 'category'),
        Index('idx_llm_tools_is_builtin', 'is_builtin'),
        Index('idx_llm_tools_is_enabled', 'is_enabled'),
        {'comment': 'LLM工具定义表'}
    )

    # ==================== 基本信息 ====================
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        comment='工具名称（英文标识符）'
    )
    
    label: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment='工具显示名称'
    )
    
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment='工具描述（供LLM理解）'
    )
    
    icon: Mapped[Optional[str]] = mapped_column(
        String(500),
        comment='工具图标URL'
    )

    # ==================== 分类信息 ====================
    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default='builtin',
        comment='工具类型：builtin(内置)/custom(自定义)/api(API工具)'
    )
    
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default='general',
        comment='工具分类：general/search/code/math/data/utility'
    )

    # ==================== 工具定义 ====================
    parameters: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
        comment='工具参数定义（JSON Schema格式）'
    )
    
    # 示例：
    # {
    #     "type": "object",
    #     "properties": {
    #         "query": {
    #             "type": "string",
    #             "description": "搜索关键词"
    #         },
    #         "max_results": {
    #             "type": "integer",
    #             "description": "最大结果数",
    #             "default": 5
    #         }
    #     },
    #     "required": ["query"]
    # }

    # ==================== 执行配置 ====================
    runtime_config: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
        comment='运行时配置（API地址、认证等）'
    )
    
    # 示例：
    # {
    #     "timeout": 30,
    #     "retry_count": 3,
    #     "api_endpoint": "https://api.example.com/search",
    #     "headers": {"Authorization": "Bearer xxx"}
    # }

    # ==================== 状态控制 ====================
    is_builtin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        comment='是否内置工具'
    )
    
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        comment='是否启用'
    )
    
    # ==================== 权限控制 ====================
    created_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='SET NULL'),
        comment='创建人ID（内置工具为空）'
    )

    # ==================== 关系 ====================
    app_tools: Mapped[List["AppTool"]] = relationship(
        back_populates="tool",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Tool(id={self.id}, name={self.name}, type={self.type})>"

    def __str__(self) -> str:
        return f"{self.label} ({self.name})"

    def to_function_definition(self) -> dict:
        """
        转换为 OpenAI Function Calling 格式
        
        Returns:
            OpenAI function 定义
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }

    def to_tool_definition(self) -> dict:
        """
        转换为通用工具定义格式
        
        Returns:
            工具定义字典
        """
        return {
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "category": self.category,
            "parameters": self.parameters,
            "is_builtin": self.is_builtin
        }


class AppTool(BaseModel):
    """
    应用-工具关联表
    定义应用可以使用哪些工具及其配置
    """
    __tablename__ = "llm_app_tools"
    __table_args__ = (
        Index('idx_app_tools_app_id', 'app_id'),
        Index('idx_app_tools_tool_id', 'tool_id'),
        {'comment': 'LLM应用工具关联表'}
    )

    # ==================== 关联字段 ====================
    app_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("llm_apps.id", ondelete='CASCADE'),
        nullable=False,
        comment='应用ID'
    )
    
    tool_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("llm_tools.id", ondelete='CASCADE'),
        nullable=False,
        comment='工具ID'
    )

    # ==================== 配置覆盖 ====================
    config_override: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
        comment='工具配置覆盖（可覆盖工具默认配置）'
    )

    # ==================== 状态控制 ====================
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        comment='是否启用'
    )
    
    priority: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment='优先级（数值越大优先级越高）'
    )

    # ==================== 关系 ====================
    app: Mapped["LLMApp"] = relationship(back_populates="tools")
    tool: Mapped["Tool"] = relationship(back_populates="app_tools")

    def __repr__(self) -> str:
        return f"<AppTool(app_id={self.app_id}, tool_id={self.tool_id})>"

    def get_effective_config(self) -> dict:
        """
        获取生效的配置（合并工具默认配置和覆盖配置）
        
        Returns:
            合并后的配置
        """
        base_config = self.tool.runtime_config.copy() if self.tool else {}
        base_config.update(self.config_override)
        return base_config

