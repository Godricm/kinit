#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : message.py
# @IDE            : PyCharm
# @desc           : 消息模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index, Text, JSON, DateTime, Float, Numeric
from sqlalchemy.dialects.mysql import TINYINT
from db.db_base import BaseModel
from datetime import datetime
import uuid


class Message(BaseModel):
    """
    消息表 - v2.0 升级版（参照 Dify 架构）
    """
    __tablename__ = "messages"
    __table_args__ = (
        Index('idx_messages_conversation_id', 'conversation_id'),
        Index('idx_messages_role', 'role'),
        Index('idx_msg_uuid', 'uuid', unique=True),
        Index('idx_msg_conv_uuid', 'conversation_uuid'),
        Index('idx_msg_workflow_run', 'workflow_run_id'),
        Index('idx_msg_parent', 'parent_message_id'),
        Index('idx_msg_end_user', 'from_source', 'from_end_user_id'),
        Index('idx_msg_account', 'from_source', 'from_account_id'),
        Index('idx_msg_status', 'status'),
        {'comment': '消息表'}
    )

    # ==================== 核心字段 ====================
    conversation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("conversations.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='对话ID（保留兼容性）'
    )
    
    # ==================== 新增字段（参照 Dify） ====================
    
    # UUID 支持
    uuid: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        unique=True,
        default=lambda: str(uuid.uuid4()),
        comment='UUID 标识符（分布式友好）'
    )
    conversation_uuid: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        comment='对话 UUID（外键引用）'
    )
    
    # 工作流相关
    workflow_run_id: Mapped[str | None] = mapped_column(
        String(36),
        comment='工作流运行 ID'
    )
    
    # 消息来源
    from_source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default='api',
        comment='来源：api/console/web'
    )
    from_end_user_id: Mapped[str | None] = mapped_column(
        String(255),
        comment='终端用户标识（如果来源是 API）'
    )
    from_account_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='SET NULL'),
        comment='账户 ID（如果来源是控制台）'
    )
    
    # 消息角色和内容
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment='角色：user/assistant/system/tool'
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default='',
        comment='消息内容'
    )
    
    # 模型配置
    model_provider: Mapped[str | None] = mapped_column(
        String(255),
        comment='模型提供商（如：openai/anthropic）'
    )
    model_id: Mapped[str | None] = mapped_column(
        String(255),
        comment='模型 ID（如：gpt-4）'
    )
    override_model_configs: Mapped[dict | None] = mapped_column(
        JSON,
        comment='运行时覆盖的模型配置（JSON格式）'
    )
    
    # Token 和费用统计（精度提升）
    message_tokens: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0',
        comment='输入 tokens 数量'
    )
    message_unit_price: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0',
        comment='输入 token 单价'
    )
    message_price_unit: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0.001',
        comment='输入价格单位（默认每千tokens）'
    )
    message_price: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0',
        comment='输入总费用'
    )
    
    answer_tokens: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0',
        comment='输出 tokens 数量'
    )
    answer_unit_price: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0',
        comment='输出 token 单价'
    )
    answer_price_unit: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0.001',
        comment='输出价格单位（默认每千tokens）'
    )
    answer_price: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0',
        comment='输出总费用'
    )
    
    total_price: Mapped[float] = mapped_column(
        Numeric(10, 7),
        nullable=False,
        server_default='0',
        comment='总费用（输入+输出）'
    )
    currency: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        server_default='USD',
        comment='货币单位'
    )
    
    # 性能指标
    provider_response_latency: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        server_default='0',
        comment='模型提供商响应延迟（毫秒）'
    )
    
    # 元数据
    meta_info: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        comment='元数据（JSON格式，如：引用、工具调用等）'
    )
    
    # 反馈系统
    feedback_rating: Mapped[str | None] = mapped_column(
        String(20),
        comment='反馈评级：like/dislike/null'
    )
    feedback_content: Mapped[str | None] = mapped_column(
        Text,
        comment='反馈内容（用户评论）'
    )
    feedback_from_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='SET NULL'),
        comment='反馈者用户 ID'
    )
    feedback_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        comment='反馈时间'
    )
    
    # 注释系统
    annotation_id: Mapped[int | None] = mapped_column(
        Integer,
        comment='注释 ID（如果被标注）'
    )
    annotation_hit_history_id: Mapped[int | None] = mapped_column(
        Integer,
        comment='注释命中历史 ID'
    )
    
    # Agent 相关
    agent_based: Mapped[int] = mapped_column(
        TINYINT(1),
        nullable=False,
        server_default='0',
        comment='是否基于 Agent（0-否 1-是）'
    )
    
    # 消息状态
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default='normal',
        comment='状态：normal/stopped/error'
    )
    error: Mapped[str | None] = mapped_column(
        Text,
        comment='错误信息（如果状态为 error）'
    )
    
    # 消息树（多版本回答）
    parent_message_id: Mapped[str | None] = mapped_column(
        String(36),
        comment='父消息 ID（用于消息树和多版本回答）'
    )
    
    # 兼容性字段（可选）
    token_count: Mapped[int | None] = mapped_column(
        Integer,
        comment='Token数量（兼容旧版，已废弃）'
    )
    model: Mapped[str | None] = mapped_column(
        String(255),
        comment='使用的模型（兼容旧版，已废弃）'
    )
    
    # ==================== 关系 ====================
    conversation: Mapped["Conversation"] = relationship(
        back_populates="messages",
        foreign_keys=[conversation_id]
    )
    
    agent_thoughts: Mapped[list["MessageAgentThought"]] = relationship(
        back_populates="message",
        cascade="all, delete-orphan"
    )
    
    files: Mapped[list["MessageFile"]] = relationship(
        back_populates="message",
        cascade="all, delete-orphan"
    )
    
    annotations: Mapped[list["MessageAnnotation"]] = relationship(
        back_populates="message",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Message(id={self.id}, uuid={self.uuid}, role={self.role}, status={self.status})>"
    
    def __str__(self) -> str:
        preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"Message[{self.role}]: {preview}"

