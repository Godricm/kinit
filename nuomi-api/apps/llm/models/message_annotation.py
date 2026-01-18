#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/11
# @File           : message_annotation.py
# @IDE            : PyCharm
# @desc           : 消息注释模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index, Text, DateTime
from db.db_base import BaseModel
from datetime import datetime


class MessageAnnotation(BaseModel):
    """
    消息注释表
    用于支持消息标注和改进功能
    """
    __tablename__ = "message_annotations"
    __table_args__ = (
        Index('idx_annotation_message_id', 'message_id'),
        Index('idx_annotation_conversation_id', 'conversation_id'),
        Index('idx_annotation_app_id', 'app_id'),
        Index('idx_annotation_question', 'question'),
        Index('idx_annotation_account_id', 'account_id'),
        Index('idx_annotation_created', 'create_datetime'),
        {'comment': '消息注释表'}
    )

    # ==================== 核心字段 ====================
    app_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("llm_apps.id", ondelete='CASCADE'),
        nullable=False,
        comment='应用 ID'
    )
    
    conversation_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        comment='对话 UUID'
    )
    
    message_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("messages.uuid", ondelete='CASCADE'),
        nullable=False,
        comment='消息 UUID'
    )
    
    # 注释内容
    question: Mapped[str | None] = mapped_column(
        Text,
        comment='原始问题'
    )
    
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment='注释内容（改进后的回答）'
    )
    
    # 命中统计
    hit_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment='命中次数'
    )
    
    # 注释者信息
    account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='CASCADE'),
        nullable=False,
        comment='注释者用户 ID'
    )
    
    # 时间信息（BaseModel 已有 create_datetime 和 update_datetime）
    
    # ==================== 关系 ====================
    message: Mapped["Message"] = relationship(
        back_populates="annotations"
    )
    
    hit_histories: Mapped[list["MessageAnnotationHitHistory"]] = relationship(
        back_populates="annotation",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<MessageAnnotation(id={self.id}, message_id={self.message_id}, hit_count={self.hit_count})>"
    
    def __str__(self) -> str:
        preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"Annotation[{self.hit_count} hits]: {preview}"


class MessageAnnotationHitHistory(BaseModel):
    """
    消息注释命中历史表
    用于跟踪注释的使用情况
    """
    __tablename__ = "message_annotation_hit_histories"
    __table_args__ = (
        Index('idx_annotation_history_annotation_id', 'annotation_id'),
        Index('idx_annotation_history_message_id', 'message_id'),
        Index('idx_annotation_history_created', 'create_datetime'),
        {'comment': '消息注释命中历史表'}
    )

    # ==================== 核心字段 ====================
    annotation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("message_annotations.id", ondelete='CASCADE'),
        nullable=False,
        comment='注释 ID'
    )
    
    message_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        comment='命中的消息 UUID'
    )
    
    # 相似度分数
    score: Mapped[float] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment='相似度分数（0-100）'
    )
    
    # 匹配的问题
    question: Mapped[str | None] = mapped_column(
        Text,
        comment='匹配的问题'
    )
    
    # 来源信息
    source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default='manual',
        comment='来源：manual/auto'
    )
    
    # 账户信息
    account_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='SET NULL'),
        comment='使用者用户 ID'
    )
    
    # ==================== 关系 ====================
    annotation: Mapped["MessageAnnotation"] = relationship(
        back_populates="hit_histories"
    )
    
    def __repr__(self) -> str:
        return f"<MessageAnnotationHitHistory(id={self.id}, annotation_id={self.annotation_id}, score={self.score})>"
    
    def __str__(self) -> str:
        return f"AnnotationHit[score={self.score}]: annotation_id={self.annotation_id}"

