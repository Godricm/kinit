#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : dataset.py
# @IDE            : PyCharm
# @desc           : 知识库和文档模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index, Text, JSON
from db.db_base import BaseModel


class Dataset(BaseModel):
    """
    知识库表
    """
    __tablename__ = "datasets"
    __table_args__ = (
        Index('idx_datasets_created_by', 'created_by'),
        {'comment': '知识库表'}
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False, comment='知识库名称')
    description: Mapped[str | None] = mapped_column(Text, comment='知识库描述')
    indexing_technique: Mapped[str | None] = mapped_column(String(50), comment='索引技术：high_quality/economy')
    embedding_model: Mapped[str | None] = mapped_column(String(255), comment='嵌入模型')
    embedding_model_provider: Mapped[str | None] = mapped_column(String(255), comment='嵌入模型提供商')
    # TODO: 权限功能待实现，目前默认公开
    permission: Mapped[str] = mapped_column(String(50), default="public", comment='权限：public(公开) - 待实现更多权限类型')
    data_source_type: Mapped[str] = mapped_column(String(50), comment='数据源类型：manual/website/api')
    document_count: Mapped[int] = mapped_column(Integer, default=0, comment='文档数量')
    word_count: Mapped[int] = mapped_column(Integer, default=0, comment='总字数')
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='CASCADE'),
        nullable=False,
        comment='创建人ID'
    )
    
    # RAG增强配置
    embedding_config: Mapped[dict | None] = mapped_column(
        JSON,
        comment='Embedding配置（提供商、模型、API密钥等）'
    )
    chunk_config: Mapped[dict | None] = mapped_column(
        JSON,
        comment='分块配置（策略、大小、重叠等）'
    )
    retrieval_config: Mapped[dict | None] = mapped_column(
        JSON,
        comment='检索配置（检索策略、重排序、混合搜索等）'
    )
    
    # 关系
    documents: Mapped[list["DatasetDocument"]] = relationship(back_populates="dataset", cascade="all, delete-orphan")


class DatasetDocument(BaseModel):
    """
    文档表
    """
    __tablename__ = "dataset_documents"
    __table_args__ = (
        Index('idx_dataset_documents_dataset_id', 'dataset_id'),
        Index('idx_dataset_documents_status', 'indexing_status'),
        Index('idx_dataset_documents_created_at', 'create_datetime'),
        {'comment': '文档表'}
    )

    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='知识库ID'
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment='文档名称')
    file_name: Mapped[str] = mapped_column(String(500), comment='文件名')
    file_type: Mapped[str] = mapped_column(String(50), comment='文件类型：pdf/docx/md/txt')
    file_size: Mapped[int] = mapped_column(Integer, comment='文件大小（字节）')
    file_url: Mapped[str] = mapped_column(String(1000), comment='文件URL（MinIO/OSS/本地）')
    storage_type: Mapped[str] = mapped_column(String(20), comment='存储类型：local/oss/minio')
    data_source_info: Mapped[dict | None] = mapped_column(JSON, comment='数据源信息（JSON格式）')
    indexing_status: Mapped[str] = mapped_column(String(20), default="waiting", comment='索引状态：waiting/indexing/indexed/error')
    error: Mapped[str | None] = mapped_column(Text, comment='错误信息')
    word_count: Mapped[int] = mapped_column(Integer, default=0, comment='字数')
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, comment='分段数量')
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='CASCADE'),
        nullable=False,
        comment='创建人ID'
    )
    
    # 关系
    dataset: Mapped["Dataset"] = relationship(back_populates="documents")
    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")

