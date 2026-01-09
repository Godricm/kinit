#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : conversation.py
# @IDE            : PyCharm
# @desc           : 对话 CRUD

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from sqlalchemy import func, select
from typing import Any
from core.crud import DalBase
from .. import models, schemas


class ConversationDal(DalBase):
    """对话数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(ConversationDal, self).__init__()
        self.db = db
        self.model = models.Conversation
        self.schema = schemas.ConversationSimpleOut
    
    async def create_data(
            self,
            data: schemas.ConversationIn,
            user_id: int,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """创建对话"""
        obj_data = {
            "app_id": data.app_id,
            "title": data.title,
            "user_id": user_id
        }
        obj = self.model(**obj_data)
        await self.flush(obj)
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def update_last_message(self, conversation_id: int, message_id: int):
        """更新最后一条消息ID"""
        # 获取 ORM 对象而不是字典
        obj = await self.get_data(conversation_id, v_schema=None, v_return_none=True)
        if not obj:
            from core.exception import CustomException
            from utils import status
            raise CustomException("对话不存在", code=status.HTTP_ERROR)
        obj.last_message_id = message_id
        await self.flush(obj)

