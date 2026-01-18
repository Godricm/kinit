#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : model.py
# @IDE            : PyCharm
# @desc           : LLM模型列表模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Boolean, Integer, ForeignKey, Index, JSON
from db.db_base import BaseModel


class LLMModel(BaseModel):
    """
    模型列表表
    """
    __tablename__ = "llm_models"
    __table_args__ = (
        Index('idx_llm_models_provider_id', 'provider_id'),
        Index('idx_llm_models_type', 'model_type'),
        {'comment': '模型列表表'}
    )

    provider_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("llm_providers.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='提供商ID'
    )
    model_id: Mapped[str] = mapped_column(String(255), nullable=False, comment='模型ID，如：gpt-4, claude-3-sonnet')
    model_name: Mapped[str] = mapped_column(String(255), nullable=False, comment='模型显示名称')
    model_type: Mapped[str] = mapped_column(String(50), nullable=False, comment='模型类型：text/embedding/rerank/audio/video/image/speech/tts')
    tags: Mapped[dict | None] = mapped_column(JSON, comment='能力标签：["multimodal", "vision", "function-calling", "recommended"]')
    capabilities: Mapped[dict] = mapped_column(JSON, comment='能力配置（JSON格式）')
    config: Mapped[dict | None] = mapped_column(JSON, comment='模型特定配置（JSON格式）')
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, comment='是否启用')
    
    # 关系
    provider: Mapped["LLMProvider"] = relationship(back_populates="models")

