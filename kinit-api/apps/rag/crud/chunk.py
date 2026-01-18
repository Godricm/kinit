#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : chunk.py
# @IDE            : PyCharm
# @desc           : 文档分段 CRUD

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.crud import DalBase
from ..models.chunk import DocumentChunk


class ChunkDal(DalBase):
    """
    文档分段数据访问层
    """

    def __init__(self, db: AsyncSession):
        super().__init__()
        self.db = db
        self.model = DocumentChunk

    async def get_chunks_by_document(
        self, 
        document_id: int,
        limit: Optional[int] = None
    ) -> List[DocumentChunk]:
        """
        获取指定文档的所有分段
        
        Args:
            document_id: 文档 ID
            limit: 返回数量限制
            
        Returns:
            分段列表
        """
        query = select(self.model).where(
            self.model.document_id == document_id
        ).order_by(self.model.position)
        
        if limit:
            query = query.limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_chunks_by_dataset(
        self, 
        dataset_id: int,
        limit: Optional[int] = None
    ) -> List[DocumentChunk]:
        """
        获取指定知识库的所有分段
        
        Args:
            dataset_id: 知识库 ID
            limit: 返回数量限制
            
        Returns:
            分段列表
        """
        query = select(self.model).where(
            self.model.dataset_id == dataset_id
        ).order_by(self.model.document_id, self.model.position)
        
        if limit:
            query = query.limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_chunk_by_vector_id(self, vector_id: str) -> Optional[DocumentChunk]:
        """
        根据向量 ID 获取分段
        
        Args:
            vector_id: Qdrant 中的向量 ID
            
        Returns:
            分段对象
        """
        query = select(self.model).where(self.model.vector_id == vector_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def delete_chunks_by_document(self, document_id: int) -> int:
        """
        删除指定文档的所有分段
        
        Args:
            document_id: 文档 ID
            
        Returns:
            删除的数量
        """
        from sqlalchemy import delete
        
        stmt = delete(self.model).where(self.model.document_id == document_id)
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount

    async def delete_chunks_by_dataset(self, dataset_id: int) -> int:
        """
        删除指定知识库的所有分段
        
        Args:
            dataset_id: 知识库 ID
            
        Returns:
            删除的数量
        """
        from sqlalchemy import delete
        
        stmt = delete(self.model).where(self.model.dataset_id == dataset_id)
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount

    async def count_by_dataset(self, dataset_id: int) -> int:
        """
        统计知识库的分段数量
        
        Args:
            dataset_id: 知识库 ID
            
        Returns:
            分段数量
        """
        from sqlalchemy import func
        
        query = select(func.count()).select_from(self.model).where(
            self.model.dataset_id == dataset_id
        )
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def search_chunks(
        self,
        dataset_id: int,
        keyword: str,
        limit: int = 10
    ) -> List[DocumentChunk]:
        """
        关键词搜索分段（用于 BM25）
        
        Args:
            dataset_id: 知识库 ID
            keyword: 搜索关键词
            limit: 返回数量
            
        Returns:
            匹配的分段列表
        """
        query = select(self.model).where(
            self.model.dataset_id == dataset_id,
            self.model.content.contains(keyword)
        ).limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())

