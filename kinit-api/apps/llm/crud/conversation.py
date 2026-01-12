#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 2.0
# @Create Time    : 2025/01/08
# @File           : conversation.py
# @IDE            : PyCharm
# @desc           : 对话 CRUD（v2.0 升级版）

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from sqlalchemy import func, select, update
from typing import Any, Optional
from core.crud import DalBase
from .. import models, schemas
import uuid


class ConversationDal(DalBase):
    """
    对话数据访问层 v2.0
    
    主要改进：
    1. 支持 UUID 查询
    2. 支持新字段（mode, from_source, model_provider 等）
    3. 支持对话统计（dialogue_count）
    """
    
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
        """创建对话（v2.0 升级版）"""
        obj_data = {
            "uuid": str(uuid.uuid4()),
            "app_id": data.app_id,
            "title": data.title,
            "user_id": user_id,
            "mode": data.mode,
            "from_source": data.from_source,
            "from_end_user_id": data.from_end_user_id,
            "from_account_id": data.from_account_id,
            "model_provider": data.model_provider,
            "model_id": data.model_id,
            "override_model_configs": data.override_model_configs,
            "system_instruction": data.system_instruction,
            "inputs": data.inputs or {},
            "status": "normal",
            "dialogue_count": 0
        }
        obj = self.model(**obj_data)
        await self.flush(obj)
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def get_by_uuid(
            self,
            conversation_uuid: str,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        通过 UUID 获取对话
        
        :param conversation_uuid: 对话 UUID
        :param v_options: 加载选项
        :param v_return_obj: 是否返回 ORM 对象
        :param v_schema: 输出 Schema
        :return: 对话数据或对象
        """
        result = await self.db.execute(
            select(self.model).where(self.model.uuid == conversation_uuid)
        )
        obj = result.scalar_one_or_none()
        if not obj:
            return None
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def update_last_message(self, conversation_id: int, message_id: int):
        """
        更新最后一条消息ID
        
        :param conversation_id: 对话 ID（INT）
        :param message_id: 消息 ID（INT）
        """
        obj = await self.get_data(conversation_id, v_schema=None, v_return_none=True)
        if not obj:
            from core.exception import CustomException
            from utils import status
            raise CustomException("对话不存在", code=status.HTTP_ERROR)
        obj.last_message_id = message_id
        await self.flush(obj)
    
    async def increment_dialogue_count(self, conversation_id: int):
        """
        增加对话轮数
        
        :param conversation_id: 对话 ID（INT）
        """
        await self.db.execute(
            update(self.model)
            .where(self.model.id == conversation_id)
            .values(dialogue_count=self.model.dialogue_count + 1)
        )
        await self.db.commit()
    
    async def update_summary(self, conversation_id: int, summary: str):
        """
        更新对话摘要
        
        :param conversation_id: 对话 ID（INT）
        :param summary: AI 生成的摘要
        """
        await self.db.execute(
            update(self.model)
            .where(self.model.id == conversation_id)
            .values(summary=summary)
        )
        await self.db.commit()
    
    async def mark_as_read(self, conversation_id: int, account_id: int):
        """
        标记对话为已读
        
        :param conversation_id: 对话 ID（INT）
        :param account_id: 阅读者账户 ID
        """
        from datetime import datetime
        await self.db.execute(
            update(self.model)
            .where(self.model.id == conversation_id)
            .values(
                read_at=datetime.now(),
                read_account_id=account_id
            )
        )
        await self.db.commit()
    
    async def pin_conversation(self, conversation_id: int, is_pinned: bool = True):
        """
        置顶/取消置顶对话
        
        :param conversation_id: 对话 ID（INT）
        :param is_pinned: 是否置顶
        """
        await self.db.execute(
            update(self.model)
            .where(self.model.id == conversation_id)
            .values(is_pinned=1 if is_pinned else 0)
        )
        await self.db.commit()
    
    async def get_user_conversations(
        self,
        user_id: int,
        app_id: Optional[int] = None,
        mode: Optional[str] = None,
        limit: int = 20,
        offset: int = 0
    ) -> list[dict]:
        """
        获取用户的对话列表
        
        :param user_id: 用户 ID
        :param app_id: 应用 ID（可选过滤）
        :param mode: 对话模式（可选过滤）
        :param limit: 每页数量
        :param offset: 偏移量
        :return: 对话列表
        """
        from sqlalchemy import false
        
        query = select(self.model).where(
            self.model.user_id == user_id,
            self.model.is_delete == false()  # 使用 BaseModel 的 is_delete 字段
        )
        
        if app_id:
            query = query.where(self.model.app_id == app_id)
        if mode:
            query = query.where(self.model.mode == mode)
        
        query = query.order_by(
            self.model.is_pinned.desc(),  # 置顶的在前
            self.model.update_datetime.desc()  # 最近更新的在前
        ).limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        objs = result.scalars().all()
        
        return [await self.out_dict(obj) for obj in objs]

