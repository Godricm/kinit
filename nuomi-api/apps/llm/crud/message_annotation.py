#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/11
# @File           : message_annotation.py
# @IDE            : PyCharm
# @desc           : 消息注释 CRUD

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from sqlalchemy import select, update, func
from typing import Any, List, Optional
from core.crud import DalBase
from .. import models, schemas


class MessageAnnotationDal(DalBase):
    """消息注释数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(MessageAnnotationDal, self).__init__()
        self.db = db
        self.model = models.MessageAnnotation
        self.schema = schemas.MessageAnnotationOut
    
    async def create_annotation(
        self,
        app_id: int,
        conversation_id: str,
        message_id: str,
        question: Optional[str],
        content: str,
        account_id: int
    ) -> models.MessageAnnotation:
        """
        创建消息注释
        
        :param app_id: 应用 ID
        :param conversation_id: 对话 UUID
        :param message_id: 消息 UUID
        :param question: 原始问题
        :param content: 注释内容（改进后的回答）
        :param account_id: 注释者用户 ID
        :return: 注释对象
        """
        annotation = self.model(
            app_id=app_id,
            conversation_id=conversation_id,
            message_id=message_id,
            question=question,
            content=content,
            account_id=account_id,
            hit_count=0
        )
        self.db.add(annotation)
        await self.db.flush()
        await self.db.refresh(annotation)
        return annotation
    
    async def get_by_message_id(
        self,
        message_id: str
    ) -> Optional[models.MessageAnnotation]:
        """
        通过消息 UUID 获取注释
        
        :param message_id: 消息 UUID
        :return: 注释对象或 None
        """
        result = await self.db.execute(
            select(self.model).where(self.model.message_id == message_id)
        )
        return result.scalar_one_or_none()
    
    async def get_app_annotations(
        self,
        app_id: int,
        limit: int = 100,
        offset: int = 0
    ) -> List[dict]:
        """
        获取应用的所有注释
        
        :param app_id: 应用 ID
        :param limit: 每页数量
        :param offset: 偏移量
        :return: 注释列表
        """
        result = await self.db.execute(
            select(self.model)
            .where(self.model.app_id == app_id)
            .order_by(self.model.create_datetime.desc())
            .limit(limit)
            .offset(offset)
        )
        objs = result.scalars().all()
        return [await self.out_dict(obj) for obj in objs]
    
    async def increment_hit_count(self, annotation_id: int):
        """
        增加注释命中次数
        
        :param annotation_id: 注释 ID
        """
        await self.db.execute(
            update(self.model)
            .where(self.model.id == annotation_id)
            .values(hit_count=self.model.hit_count + 1)
        )
        await self.db.commit()
    
    async def update_annotation(
        self,
        annotation_id: int,
        question: Optional[str] = None,
        content: Optional[str] = None
    ):
        """
        更新注释内容
        
        :param annotation_id: 注释 ID
        :param question: 原始问题（可选）
        :param content: 注释内容（可选）
        """
        update_data = {}
        if question is not None:
            update_data["question"] = question
        if content is not None:
            update_data["content"] = content
        
        if update_data:
            await self.db.execute(
                update(self.model)
                .where(self.model.id == annotation_id)
                .values(**update_data)
            )
            await self.db.commit()
    
    async def delete_annotation(self, annotation_id: int):
        """
        删除注释
        
        :param annotation_id: 注释 ID
        """
        annotation = await self.get_data(annotation_id, v_return_obj=True)
        if annotation:
            await self.db.delete(annotation)
            await self.db.commit()
    
    async def get_annotation_stats(self, app_id: int) -> dict:
        """
        获取应用的注释统计
        
        :param app_id: 应用 ID
        :return: 统计数据
        """
        result = await self.db.execute(
            select(
                func.count(self.model.id).label("total"),
                func.sum(self.model.hit_count).label("total_hits")
            )
            .where(self.model.app_id == app_id)
        )
        row = result.first()
        return {
            "total_annotations": row.total or 0,
            "total_hits": row.total_hits or 0
        }


class MessageAnnotationHitHistoryDal(DalBase):
    """消息注释命中历史数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(MessageAnnotationHitHistoryDal, self).__init__()
        self.db = db
        self.model = models.MessageAnnotationHitHistory
    
    async def create_hit_history(
        self,
        annotation_id: int,
        message_id: str,
        score: int,
        question: Optional[str],
        source: str,
        account_id: Optional[int]
    ) -> models.MessageAnnotationHitHistory:
        """
        创建注释命中历史
        
        :param annotation_id: 注释 ID
        :param message_id: 命中的消息 UUID
        :param score: 相似度分数（0-100）
        :param question: 匹配的问题
        :param source: 来源（manual/auto）
        :param account_id: 使用者用户 ID
        :return: 命中历史对象
        """
        history = self.model(
            annotation_id=annotation_id,
            message_id=message_id,
            score=score,
            question=question,
            source=source,
            account_id=account_id
        )
        self.db.add(history)
        await self.db.flush()
        await self.db.refresh(history)
        return history
    
    async def get_annotation_histories(
        self,
        annotation_id: int,
        limit: int = 50
    ) -> List[dict]:
        """
        获取注释的命中历史
        
        :param annotation_id: 注释 ID
        :param limit: 返回数量限制
        :return: 命中历史列表
        """
        result = await self.db.execute(
            select(self.model)
            .where(self.model.annotation_id == annotation_id)
            .order_by(self.model.create_datetime.desc())
            .limit(limit)
        )
        objs = result.scalars().all()
        return [await self.out_dict(obj) for obj in objs]

