#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : prompt.py
# @IDE            : PyCharm
# @desc           : 提示词模板模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Boolean, Integer, ForeignKey, Index, JSON, Text
from db.db_base import BaseModel


class PromptTemplate(BaseModel):
    """
    提示词模板表
    """
    __tablename__ = "prompt_templates"
    __table_args__ = (
        Index('idx_prompt_templates_app_id', 'app_id'),
        {'comment': '提示词模板表'}
    )

    app_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("llm_apps.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='应用ID'
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment='模板名称')
    content: Mapped[str] = mapped_column(Text, nullable=False, comment='Prompt内容')
    variables: Mapped[list] = mapped_column(JSON, comment='变量列表（JSON格式）')
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, comment='是否系统提示词')
    
    # 关系
    app: Mapped["LLMApp"] = relationship(back_populates="prompt_templates")

