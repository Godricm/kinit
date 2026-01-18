#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : dataset.py
# @IDE            : PyCharm
# @desc           : 知识库 Schemas

from pydantic import BaseModel, Field, ConfigDict, field_validator
from core.data_types import DatetimeStr
from typing import Optional, List


class DatasetBase(BaseModel):
    """知识库基础模型"""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    name: str = Field(..., max_length=255, description="知识库名称")
    description: Optional[str] = Field(None, description="知识库描述")
    indexing_technique: Optional[str] = Field(default="high_quality", description="索引技术：high_quality/economy")
    embedding_model: Optional[str] = Field(default=None, description="嵌入模型")
    embedding_model_provider: Optional[str] = Field(default=None, description="嵌入模型提供商")
    # TODO: 权限功能待实现，目前默认公开
    permission: str = Field(default="public", description="权限：public(公开) - 待实现")
    data_source_type: str = Field(default="manual", description="数据源类型：manual/website/api")
    
    @field_validator('description', 'embedding_model', 'embedding_model_provider', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        """将空字符串转换为 None"""
        if v == '':
            return None
        return v


class DatasetIn(DatasetBase):
    """创建知识库"""
    embedding_config: Optional[dict] = Field(None, description="Embedding配置")
    chunk_config: Optional[dict] = Field(None, description="分块配置")
    retrieval_config: Optional[dict] = Field(None, description="检索配置")


class DatasetUpdate(BaseModel):
    """更新知识库"""
    name: Optional[str] = Field(None, max_length=255, description="知识库名称")
    description: Optional[str] = Field(None, description="知识库描述")
    indexing_technique: Optional[str] = Field(None, description="索引技术")
    embedding_model: Optional[str] = Field(None, description="嵌入模型")
    embedding_model_provider: Optional[str] = Field(None, description="嵌入模型提供商")
    permission: Optional[str] = Field(None, description="权限")
    data_source_type: Optional[str] = Field(None, description="数据源类型")
    embedding_config: Optional[dict] = Field(None, description="Embedding配置")
    chunk_config: Optional[dict] = Field(None, description="分块配置")
    retrieval_config: Optional[dict] = Field(None, description="检索配置")


class DatasetOut(DatasetBase):
    """知识库输出"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_count: int = Field(0, description="文档数量")
    word_count: int = Field(0, description="总字数")
    created_by: int
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr
    # RAG配置字段
    embedding_config: Optional[dict] = Field(None, description="Embedding配置")
    chunk_config: Optional[dict] = Field(None, description="分块配置")
    retrieval_config: Optional[dict] = Field(None, description="检索配置")


class DatasetSimple(BaseModel):
    """知识库简化信息（用于下拉框等）"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    document_count: int = 0


# ==================== 文档相关 Schemas ====================

class DocumentBase(BaseModel):
    """文档基础模型"""
    name: str = Field(..., max_length=255, description="文档名称")
    file_type: Optional[str] = Field(None, description="文件类型：pdf/docx/md/txt")


class DocumentIn(DocumentBase):
    """创建文档"""
    dataset_id: int = Field(..., description="知识库ID")
    file_name: str = Field(..., description="文件名")
    file_size: int = Field(..., description="文件大小（字节）")
    file_url: str = Field(..., description="文件URL")
    storage_type: str = Field("minio", description="存储类型：local/oss/minio")
    data_source_info: Optional[dict] = Field(None, description="数据源信息")


class DocumentUpdate(BaseModel):
    """更新文档"""
    name: Optional[str] = Field(None, max_length=255, description="文档名称")
    indexing_status: Optional[str] = Field(None, description="索引状态")
    error: Optional[str] = Field(None, description="错误信息")
    word_count: Optional[int] = Field(None, description="字数")
    chunk_count: Optional[int] = Field(None, description="分段数量")


class DocumentOut(DocumentBase):
    """文档输出"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int
    file_name: str
    file_size: int
    file_url: str
    storage_type: str
    data_source_info: Optional[dict] = None
    indexing_status: str
    error: Optional[str] = None
    word_count: int = 0
    chunk_count: int = 0
    created_by: int
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr


class DocumentSimple(BaseModel):
    """文档简化信息"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    file_type: Optional[str] = None
    file_size: int
    indexing_status: str
    word_count: int = 0
    chunk_count: int = 0


class DatasetWithDocuments(DatasetOut):
    """知识库（包含文档列表）"""
    documents: List[DocumentSimple] = Field(default_factory=list, description="文档列表")


# ==================== 文件上传相关 ====================

class FileUploadResponse(BaseModel):
    """文件上传响应"""
    file_name: str = Field(..., description="文件名")
    file_size: int = Field(..., description="文件大小（字节）")
    file_url: str = Field(..., description="文件URL")
    storage_type: str = Field(..., description="存储类型")
    mime_type: Optional[str] = Field(None, description="MIME类型")


# ==================== 索引相关 ====================

class IndexingProgress(BaseModel):
    """索引进度"""
    document_id: int
    status: str = Field(..., description="状态：waiting/indexing/indexed/error")
    progress: int = Field(0, ge=0, le=100, description="进度百分比")
    message: Optional[str] = Field(None, description="进度消息")
    error: Optional[str] = Field(None, description="错误信息")

