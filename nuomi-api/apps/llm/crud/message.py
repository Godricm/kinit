#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 2.0
# @Create Time    : 2025/01/08
# @File           : message.py
# @IDE            : PyCharm
# @desc           : 消息 CRUD（v2.0 升级版）

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from sqlalchemy import select, update
from typing import Any, List, Optional
from core.crud import DalBase
from .. import models, schemas
import uuid


class MessageDal(DalBase):
    """
    消息数据访问层 v2.0
    
    主要改进：
    1. 支持 UUID 查询
    2. 支持新字段（app_id, from_source, model_provider 等）
    3. 支持反馈和注释
    4. 支持 Token 和费用统计
    """
    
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
        """创建消息（v2.0 升级版）"""
        obj_data = {
            "uuid": str(uuid.uuid4()),
            "conversation_id": data.conversation_id,
            "conversation_uuid": data.conversation_uuid or "",  # 需要从 conversation 获取
            "role": data.role,
            "content": data.content,
            "meta_info": data.meta_info,
            "from_source": data.from_source,
            "from_end_user_id": data.from_end_user_id,
            "from_account_id": data.from_account_id,
            "workflow_run_id": data.workflow_run_id,
            "model_provider": data.model_provider,
            "model_id": data.model_id,
            "override_model_configs": data.override_model_configs,
            "agent_based": data.agent_based,
            "parent_message_id": data.parent_message_id,
            "status": "normal",
            # 兼容旧字段
            "token_count": getattr(data, 'token_count', None),
            "model": getattr(data, 'model', None)
        }
        obj = self.model(**obj_data)
        await self.flush(obj)
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def get_by_uuid(
            self,
            message_uuid: str,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        通过 UUID 获取消息
        
        :param message_uuid: 消息 UUID
        :param v_options: 加载选项
        :param v_return_obj: 是否返回 ORM 对象
        :param v_schema: 输出 Schema
        :return: 消息数据或对象
        """
        result = await self.db.execute(
            select(self.model).where(self.model.uuid == message_uuid)
        )
        obj = result.scalar_one_or_none()
        if not obj:
            return None
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def get_conversation_messages(
        self,
        conversation_id: int,
        limit: int = 100,
        include_deleted: bool = False,
        before_id: int | None = None
    ) -> tuple[List[schemas.MessageOut], bool]:
        """
        获取对话的消息（支持分页）
        
        :param conversation_id: 对话 ID（INT）
        :param limit: 返回数量限制
        :param include_deleted: 是否包含已删除消息
        :param before_id: 获取此消息ID之前的消息（用于向上加载更多）
        :return: (消息列表, 是否还有更多消息)
        """
        from sqlalchemy import false, func
        
        query = select(self.model).where(self.model.conversation_id == conversation_id)
        
        # 使用 BaseModel 的 is_delete 字段进行软删除过滤
        if not include_deleted:
            query = query.where(self.model.is_delete == false())
        
        # 游标分页：获取 before_id 之前的消息
        if before_id:
            query = query.where(self.model.id < before_id)
        
        # 按时间倒序获取（最新的在前），然后反转
        query = query.order_by(self.model.create_datetime.desc()).limit(limit + 1)
        
        result = await self.db.execute(query)
        objs = list(result.scalars().all())
        
        # 检查是否还有更多消息
        has_more = len(objs) > limit
        if has_more:
            objs = objs[:limit]
        
        # 反转回正序（时间升序）
        objs.reverse()
        
        messages = [await self.out_dict(obj, v_schema=schemas.MessageOut) for obj in objs]
        return messages, has_more
    
    async def get_conversation_messages_by_uuid(
        self,
        conversation_uuid: str,
        limit: int = 100,
        include_deleted: bool = False
    ) -> List[schemas.MessageOut]:
        """
        通过对话 UUID 获取消息列表
        
        :param conversation_uuid: 对话 UUID
        :param limit: 返回数量限制
        :param include_deleted: 是否包含已删除消息
        :return: 消息列表
        """
        query = select(self.model).where(self.model.conversation_uuid == conversation_uuid)
        
        if not include_deleted:
            query = query.where(self.model.status != "deleted")
        
        query = query.order_by(self.model.create_datetime).limit(limit)
        
        result = await self.db.execute(query)
        objs = result.scalars().all()
        
        return [await self.out_dict(obj, v_schema=schemas.MessageOut) for obj in objs]
    
    async def update_feedback(
        self,
        message_id: int,
        rating: str,
        content: Optional[str],
        user_id: int
    ):
        """
        更新消息反馈
        
        :param message_id: 消息 ID（INT）
        :param rating: 评级（like/dislike）
        :param content: 反馈内容
        :param user_id: 反馈用户 ID
        """
        from datetime import datetime
        await self.db.execute(
            update(self.model)
            .where(self.model.id == message_id)
            .values(
                feedback_rating=rating,
                feedback_content=content,
                feedback_from_user_id=user_id,
                feedback_at=datetime.now()
            )
        )
        await self.db.commit()
    
    async def update_token_usage(
        self,
        message_id: int,
        prompt_tokens: float,
        completion_tokens: float,
        total_price: float = 0.0,
        latency: float = 0.0
    ):
        """
        更新 Token 使用统计
        
        :param message_id: 消息 ID（INT）
        :param prompt_tokens: 输入 tokens
        :param completion_tokens: 输出 tokens
        :param total_price: 总费用
        :param latency: 响应延迟（毫秒）
        """
        await self.db.execute(
            update(self.model)
            .where(self.model.id == message_id)
            .values(
                message_tokens=prompt_tokens,
                answer_tokens=completion_tokens,
                total_price=total_price,
                provider_response_latency=latency
            )
        )
        await self.db.commit()
    
    async def mark_as_error(
        self,
        message_id: int,
        error_message: str
    ):
        """
        标记消息为错误状态
        
        :param message_id: 消息 ID（INT）
        :param error_message: 错误信息
        """
        await self.db.execute(
            update(self.model)
            .where(self.model.id == message_id)
            .values(
                status="error",
                error=error_message
            )
        )
        await self.db.commit()
    
    async def get_app_messages(
        self,
        app_id: int,
        limit: int = 100,
        offset: int = 0,
        role: Optional[str] = None
    ) -> List[schemas.MessageOut]:
        """
        获取应用的消息列表
        
        :param app_id: 应用 ID
        :param limit: 每页数量
        :param offset: 偏移量
        :param role: 角色过滤（可选）
        :return: 消息列表
        """
        query = select(self.model).where(self.model.app_id == app_id)
        
        if role:
            query = query.where(self.model.role == role)
        
        query = query.order_by(self.model.create_datetime.desc()).limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        objs = result.scalars().all()
        
        return [await self.out_dict(obj, v_schema=schemas.MessageOut) for obj in objs]
