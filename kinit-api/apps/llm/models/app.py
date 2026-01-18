#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : app.py
# @IDE            : PyCharm
# @desc           : LLM应用模型

from typing import List, TYPE_CHECKING
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Boolean, Integer, ForeignKey, Index, JSON, Text, Table
from db.db_base import BaseModel

if TYPE_CHECKING:
    from .tool import AppTool


class LLMApp(BaseModel):
    """
    应用主表
    """
    __tablename__ = "llm_apps"
    __table_args__ = (
        Index('idx_llm_apps_mode', 'mode'),
        Index('idx_llm_apps_status', 'status'),
        Index('idx_llm_apps_created_by', 'created_by'),
        {'comment': 'LLM应用主表'}
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False, comment='应用名称')
    description: Mapped[str | None] = mapped_column(Text, comment='应用描述')
    icon: Mapped[str | None] = mapped_column(String(500), comment='图标URL')
    mode: Mapped[str] = mapped_column(String(50), nullable=False, comment='应用模式：chat/completion/agent/workflow')
    config: Mapped[dict] = mapped_column(JSON, nullable=False, comment='应用配置（JSON格式）')
    status: Mapped[str] = mapped_column(String(20), default="draft", comment='应用状态：draft/published/archived')
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, comment='是否公开')
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='创建人ID'
    )
    
    # ==================== 关系 ====================
    tools: Mapped[List["AppTool"]] = relationship(
        back_populates="app",
        cascade="all, delete-orphan"
    )
    

