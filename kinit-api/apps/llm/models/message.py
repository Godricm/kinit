#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : message.py
# @IDE            : PyCharm
# @desc           : 消息模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index, Text, JSON
from db.db_base import BaseModel


class Message(BaseModel):
    """
    消息表
    """
    __tablename__ = "messages"
    __table_args__ = (
        Index('idx_messages_conversation_id', 'conversation_id'),
        Index('idx_messages_role', 'role'),
        {'comment': '消息表'}
    )

    conversation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("conversations.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='对话ID'
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False, comment='角色：user/assistant/system')
    content: Mapped[str] = mapped_column(Text, nullable=False, comment='消息内容')
    meta_info: Mapped[dict | None] = mapped_column("metadata", JSON, comment='元数据（JSON格式）')
    token_count: Mapped[int | None] = mapped_column(Integer, comment='Token数量')
    model: Mapped[str | None] = mapped_column(String(255), comment='使用的模型')
    
    # 关系
    conversation: Mapped["Conversation"] = relationship(back_populates="messages")

