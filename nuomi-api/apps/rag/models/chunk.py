#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : chunk.py
# @IDE            : PyCharm
# @desc           : 文档分段模型

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index, Text, JSON
from db.db_base import BaseModel

if TYPE_CHECKING:
    from .dataset import DatasetDocument


class DocumentChunk(BaseModel):
    """
    文档分段表
    注意：向量数据存储在Qdrant中，MySQL只存储元数据
    """
    __tablename__ = "document_chunks"
    __table_args__ = (
        Index('idx_document_chunks_document_id', 'document_id'),
        Index('idx_document_chunks_dataset_id', 'dataset_id'),
        Index('idx_document_chunks_position', 'position'),
        {'comment': '文档分段表'}
    )

    document_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("dataset_documents.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='文档ID'
    )
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='知识库ID'
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, comment='分段内容')
    word_count: Mapped[int] = mapped_column(Integer, default=0, comment='字数')
    position: Mapped[int] = mapped_column(Integer, comment='分段位置')
    meta_info: Mapped[dict] = mapped_column("metadata", JSON, comment='元数据（JSON格式）')
    vector_id: Mapped[str | None] = mapped_column(String(255), comment='Qdrant中的向量ID（字符串类型）')
    
    # RAG增强字段
    parent_chunk_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("document_chunks.id", ondelete='SET NULL'),
        nullable=True,
        comment='父分块ID（用于Parent-Child策略）'
    )
    chunk_hash: Mapped[str | None] = mapped_column(
        String(64),
        index=True,
        comment='分块内容哈希（用于去重）'
    )
    chunk_strategy: Mapped[str | None] = mapped_column(
        String(50),
        comment='分块策略（recursive/semantic/markdown等）'
    )
    quality_score: Mapped[float | None] = mapped_column(
        comment='分块质量分数'
    )
    
    # 关系
    document: Mapped["DatasetDocument"] = relationship(back_populates="chunks")
    parent_chunk: Mapped["DocumentChunk | None"] = relationship(
        remote_side="DocumentChunk.id",
        foreign_keys=[parent_chunk_id]
    )

