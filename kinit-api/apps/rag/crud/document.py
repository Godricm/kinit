#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : document.py
# @IDE            : PyCharm
# @desc           : 文档 CRUD

from sqlalchemy import select, update
from core.crud import DalBase
from .. import models, schemas


class DocumentDal(DalBase):
    """
    文档数据访问层
    """

    def __init__(self, db):
        super().__init__(db, models.DatasetDocument, schemas.DocumentOut)

    async def get_documents_by_dataset(
        self,
        dataset_id: int,
        params: dict,
        v_return_count: bool = True,
        v_schema=None
    ):
        """获取指定知识库的文档列表"""
        params["dataset_id"] = dataset_id
        return await self.get_datas(
            **params,
            v_return_count=v_return_count,
            v_schema=v_schema or schemas.DocumentOut
        )

    async def update_indexing_status(
        self,
        document_id: int,
        status: str,
        error: str | None = None,
        word_count: int | None = None,
        chunk_count: int | None = None
    ):
        """更新索引状态"""
        values = {"indexing_status": status}
        if error is not None:
            values["error"] = error
        if word_count is not None:
            values["word_count"] = word_count
        if chunk_count is not None:
            values["chunk_count"] = chunk_count

        update_sql = update(models.DatasetDocument).where(
            models.DatasetDocument.id == document_id
        ).values(**values)
        
        await self.db.execute(update_sql)
        await self.db.flush()

    async def get_documents_by_status(self, status: str):
        """获取指定状态的文档列表"""
        sql = select(models.DatasetDocument).where(
            models.DatasetDocument.indexing_status == status,
            models.DatasetDocument.is_delete == False
        )
        result = await self.db.execute(sql)
        return result.scalars().all()

