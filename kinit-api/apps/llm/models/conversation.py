#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : conversation.py
# @IDE            : PyCharm
# @desc           : 对话模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index, Text, JSON, DateTime, Float
from sqlalchemy.dialects.mysql import TINYINT
from db.db_base import BaseModel
from datetime import datetime
import uuid


class Conversation(BaseModel):
    """
    对话表 - v2.0 升级版（参照 Dify 架构）
    """
    __tablename__ = "conversations"
    __table_args__ = (
        Index('idx_conversations_app_id', 'app_id'),
        Index('idx_conversations_user_id', 'user_id'),
        Index('idx_conv_uuid', 'uuid', unique=True),
        Index('idx_conv_mode', 'mode'),
        Index('idx_conv_app_from_user', 'app_id', 'from_source', 'from_end_user_id'),
        Index('idx_conv_status', 'status'),
        Index('idx_conv_created', 'create_datetime'),
        {'comment': '对话表'}
    )

    # ==================== 核心字段 ====================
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
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        server_default='',
        comment='对话标题'
    )
    last_message_id: Mapped[int | None] = mapped_column(Integer, comment='最后一条消息ID')
    
    # ==================== 新增字段（参照 Dify） ====================
    
    # UUID 支持
    uuid: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        unique=True,
        default=lambda: str(uuid.uuid4()),
        comment='UUID 标识符（分布式友好）'
    )
    
    # 对话模式
    mode: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default='chat',
        comment='对话模式：chat/agent/workflow/completion'
    )
    
    # 对话来源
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
    
    # 模型配置快照
    app_model_config_id: Mapped[int | None] = mapped_column(
        Integer,
        comment='模型配置快照 ID'
    )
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
    
    # 对话摘要
    summary: Mapped[str | None] = mapped_column(
        Text,
        comment='AI 生成的对话摘要'
    )
    
    # 系统指令
    system_instruction: Mapped[str | None] = mapped_column(
        Text,
        comment='系统指令（system prompt）'
    )
    system_instruction_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment='系统指令的 token 数'
    )
    
    # 输入参数
    inputs: Mapped[dict | None] = mapped_column(
        JSON,
        server_default='{}',
        comment='用户输入参数（JSON格式）'
    )
    
    # 对话状态（业务状态，不用于删除，删除使用 BaseModel 的 is_delete）
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default='normal',
        comment='业务状态：normal/archived（删除使用 is_delete）'
    )
    
    # 调用来源
    invoke_from: Mapped[str | None] = mapped_column(
        String(50),
        comment='调用来源：web-app/service-api/explore'
    )
    
    # 阅读状态
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        comment='阅读时间'
    )
    read_account_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='SET NULL'),
        comment='阅读者账户 ID'
    )
    
    # 对话轮数（重命名自 message_count）
    dialogue_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment='对话轮数（一问一答算一轮）'
    )
    
    # 是否被标记
    is_pinned: Mapped[int] = mapped_column(
        TINYINT(1),
        nullable=False,
        server_default='0',
        comment='是否置顶（0-否 1-是）'
    )
    
    # ==================== 关系 ====================
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.create_datetime",
        foreign_keys="[Message.conversation_id]"
    )
    
    def __repr__(self) -> str:
        return f"<Conversation(id={self.id}, uuid={self.uuid}, title={self.title}, mode={self.mode})>"
    
    def __str__(self) -> str:
        return f"Conversation[{self.mode}]: {self.title}"





