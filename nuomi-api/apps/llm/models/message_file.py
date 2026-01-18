#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/11
# @File           : message_file.py
# @IDE            : PyCharm
# @desc           : 消息文件模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index, Text
from sqlalchemy.dialects.mysql import TINYINT
from db.db_base import BaseModel


class MessageFile(BaseModel):
    """
    消息文件表
    用于管理消息中的文件附件（图片、文档、视频等）
    """
    __tablename__ = "message_files"
    __table_args__ = (
        Index('idx_message_file_message_id', 'message_id'),
        Index('idx_message_file_conversation_id', 'conversation_id'),
        Index('idx_message_file_created', 'create_datetime'),
        {'comment': '消息文件表'}
    )

    # ==================== 核心字段 ====================
    message_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("messages.uuid", ondelete='CASCADE'),
        nullable=False,
        comment='消息 UUID'
    )
    
    conversation_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        comment='对话 UUID'
    )
    
    # 文件信息
    file_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment='文件类型：image/video/audio/document'
    )
    
    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment='文件名'
    )
    
    file_url: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment='文件 URL（MinIO 或其他存储）'
    )
    
    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment='文件大小（字节）'
    )
    
    mime_type: Mapped[str | None] = mapped_column(
        String(100),
        comment='MIME 类型（如：image/png）'
    )
    
    # 用户信息
    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='SET NULL'),
        comment='上传者用户 ID'
    )
    
    created_by_role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment='上传者角色：user/assistant'
    )
    
    # 元数据（注意：不能使用 metadata 作为字段名，这是 SQLAlchemy 保留字）
    meta_info: Mapped[dict | None] = mapped_column(
        String(500),
        comment='额外元数据（如：图片尺寸、视频时长等）'
    )
    
    # 状态
    is_deleted: Mapped[int] = mapped_column(
        TINYINT(1),
        nullable=False,
        server_default='0',
        comment='是否已删除（0-否 1-是）'
    )
    
    # ==================== 关系 ====================
    message: Mapped["Message"] = relationship(
        back_populates="files"
    )
    
    def __repr__(self) -> str:
        return f"<MessageFile(id={self.id}, file_name={self.file_name}, file_type={self.file_type})>"
    
    def __str__(self) -> str:
        return f"MessageFile[{self.file_type}]: {self.file_name}"

