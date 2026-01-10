#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : conversation.py
# @IDE            : PyCharm
# @desc           : 对话模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index
from db.db_base import BaseModel


class Conversation(BaseModel):
    """
    对话表
    """
    __tablename__ = "conversations"
    __table_args__ = (
        Index('idx_conversations_app_id', 'app_id'),
        Index('idx_conversations_user_id', 'user_id'),
        {'comment': '对话表'}
    )

    app_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("llm_apps.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='应用ID'
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='用户ID'
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, comment='对话标题')
    last_message_id: Mapped[int | None] = mapped_column(Integer, comment='最后一条消息ID')
    
    # 关系
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.create_datetime"
    )





