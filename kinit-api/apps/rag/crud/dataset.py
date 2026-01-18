#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : dataset.py
# @IDE            : PyCharm
# @desc           : 知识库 CRUD

from sqlalchemy import select, update, func
from sqlalchemy.orm import selectinload
from typing import Any
from core.crud import DalBase
from .. import models, schemas


class DatasetDal(DalBase):
    """
    知识库数据访问层
    """

    def __init__(self, db):
        super().__init__(db, models.Dataset, schemas.DatasetOut)

    async def get_datasets_with_count(
        self,
        v_return_count: bool = True,
        v_schema=None,
        **filters
    ):
        """获取知识库列表（带统计信息）"""
        return await self.get_datas(
            **filters,
            v_return_count=v_return_count,
            v_schema=v_schema or schemas.DatasetOut
        )

    async def get_dataset_with_documents(self, dataset_id: int):
        """获取知识库（包含文档列表）"""
        sql = select(models.Dataset).where(
            models.Dataset.id == dataset_id,
            models.Dataset.is_delete == False
        ).options(selectinload(models.Dataset.documents))

        result = await self.db.execute(sql)
        dataset = result.scalars().first()
        
        if not dataset:
            return None

        # 转换为 Pydantic Schema
        dataset_dict = schemas.DatasetOut.model_validate(dataset).model_dump()
        dataset_dict["documents"] = [
            schemas.DocumentSimple.model_validate(doc).model_dump()
            for doc in dataset.documents
            if not doc.is_delete
        ]
        
        return schemas.DatasetWithDocuments(**dataset_dict)

    async def update_document_count(self, dataset_id: int):
        """更新文档计数"""
        # 统计未删除的文档数量
        count_sql = select(func.count(models.DatasetDocument.id)).where(
            models.DatasetDocument.dataset_id == dataset_id,
            models.DatasetDocument.is_delete == False
        )
        result = await self.db.execute(count_sql)
        count = result.scalar() or 0

        # 统计总字数
        word_count_sql = select(func.sum(models.DatasetDocument.word_count)).where(
            models.DatasetDocument.dataset_id == dataset_id,
            models.DatasetDocument.is_delete == False
        )
        result = await self.db.execute(word_count_sql)
        word_count = result.scalar() or 0

        # 更新知识库
        update_sql = update(models.Dataset).where(
            models.Dataset.id == dataset_id
        ).values(
            document_count=count,
            word_count=word_count
        )
        await self.db.execute(update_sql)
        await self.db.flush()

    async def get_simple_list(self, created_by: int | None = None):
        """获取简化的知识库列表（用于下拉框）"""
        filters = {"is_delete": False}
        if created_by:
            filters["created_by"] = created_by

        datasets = await self.get_datas(
            **filters,
            v_return_count=False,
            v_schema=schemas.DatasetSimple
        )
        return datasets

    async def put_data(
            self,
            data_id: int,
            data: schemas.DatasetUpdate | dict,
            v_options: list = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        更新知识库信息
        
        :param data_id: 知识库ID
        :param data: 更新数据
        :param v_options: 查询选项
        :param v_return_obj: 是否返回对象
        :param v_schema: 指定的序列化对象
        :return: 更新后的数据
        """
        obj = await self.get_data(data_id, v_options=v_options)
        
        # 处理数据：如果是 Pydantic 模型，转换为字典；如果已经是字典，直接使用
        if isinstance(data, dict):
            update_data = data
        else:
            # 只更新提供的字段，排除 None 值
            update_data = data.model_dump(exclude_none=True)
        
        # 更新字段
        for key, value in update_data.items():
            # 确保字段存在于模型中
            if hasattr(obj, key):
                setattr(obj, key, value)
        
        await self.flush(obj)
        return await self.out_dict(obj, None, v_return_obj, v_schema)

