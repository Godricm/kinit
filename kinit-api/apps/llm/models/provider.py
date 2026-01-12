#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : provider.py
# @IDE            : PyCharm
# @desc           : 模型提供商模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Boolean, Text, Integer, ForeignKey, Index
from db.db_base import BaseModel


class LLMProvider(BaseModel):
    """
    模型提供商表
    """
    __tablename__ = "llm_providers"
    __table_args__ = (
        Index('idx_llm_providers_type', 'type'),
        Index('idx_llm_providers_created_by', 'created_by'),
        {'comment': '模型提供商表'}
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False, comment='提供商名称')
    type: Mapped[str] = mapped_column(String(50), nullable=False, comment='提供商类型：openai/anthropic/qwen/glm/moonshot/yi/deepseek/mistral/ollama/custom')
    icon: Mapped[str | None] = mapped_column(String(255), comment='图标URL')
    description: Mapped[str | None] = mapped_column(Text, comment='描述')
    config_encrypted: Mapped[str] = mapped_column(Text, nullable=False, comment='加密配置（JSON格式）')
    is_valid: Mapped[bool] = mapped_column(Boolean, default=False, comment='是否有效')
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='CASCADE'),
        nullable=False,
        comment='创建人ID'
    )
    
    # 关系
    models: Mapped[list["LLMModel"]] = relationship(back_populates="provider", cascade="all, delete-orphan")

