#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : message.py
# @IDE            : PyCharm
# @desc           : 消息 CRUD

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from typing import Any, List
from core.crud import DalBase
from .. import models, schemas


class MessageDal(DalBase):
    """消息数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(MessageDal, self).__init__()
        self.db = db
        self.model = models.Message
        self.schema = schemas.MessageOut
    
    async def create_data(
            self,
            data: schemas.MessageIn,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """创建消息"""
        obj_data = {
            "conversation_id": data.conversation_id,
            "role": data.role,
            "content": data.content,
            "meta_info": data.meta_info,
            "token_count": getattr(data, 'token_count', None),
            "model": getattr(data, 'model', None)
        }
        obj = self.model(**obj_data)
        await self.flush(obj)
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def get_conversation_messages(
        self,
        conversation_id: int,
        limit: int = 100
    ) -> List[schemas.MessageOut]:
        """获取对话的所有消息"""
        datas, _ = await self.get_datas(
            conversation_id=conversation_id,
            limit=limit,
            v_order='desc',
            v_order_field='create_datetime',
            v_schema=schemas.MessageOut
        )
        # 按创建时间正序返回（最新的在后）
        return list(reversed(datas))

