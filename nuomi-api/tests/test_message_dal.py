#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 MessageDal v2.0
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from apps.llm.crud import MessageDal, ConversationDal
from apps.llm.schemas import MessageIn, ConversationIn
from apps.llm.models import Message


class TestMessageDal:
    """MessageDal 单元测试"""
    
    @pytest.mark.asyncio
    async def test_create_message(self, db_session: AsyncSession):
        """测试创建消息"""
        # 先创建对话
        conv_dal = ConversationDal(db_session)
        conv_data = ConversationIn(
            app_id=1,
            title="测试对话",
            mode="chat",
            from_source="api"
        )
        conv = await conv_dal.create_data(conv_data, user_id=1)
        
        # 创建消息
        msg_dal = MessageDal(db_session)
        msg_data = MessageIn(
            conversation_id=conv["id"],
            conversation_uuid=conv["uuid"],
            app_id=1,
            role="user",
            content="你好",
            from_source="api"
        )
        result = await msg_dal.create_data(msg_data)
        
        # 断言
        assert result is not None
        assert result["content"] == "你好"
        assert result["role"] == "user"
        assert result["uuid"] is not None
        assert result["conversation_uuid"] == conv["uuid"]
        assert result["status"] == "normal"
    
    @pytest.mark.asyncio
    async def test_get_by_uuid(self, db_session: AsyncSession):
        """测试通过 UUID 获取消息"""
        # 创建对话和消息
        conv_dal = ConversationDal(db_session)
        conv_data = ConversationIn(app_id=1, title="测试", mode="chat", from_source="api")
        conv = await conv_dal.create_data(conv_data, user_id=1)
        
        msg_dal = MessageDal(db_session)
        msg_data = MessageIn(
            conversation_id=conv["id"],
            conversation_uuid=conv["uuid"],
            app_id=1,
            role="user",
            content="UUID测试",
            from_source="api"
        )
        created = await msg_dal.create_data(msg_data)
        msg_uuid = created["uuid"]
        
        # 通过 UUID 获取
        result = await msg_dal.get_by_uuid(msg_uuid)
        
        # 断言
        assert result is not None
        assert result["uuid"] == msg_uuid
        assert result["content"] == "UUID测试"
    
    @pytest.mark.asyncio
    async def test_get_conversation_messages(self, db_session: AsyncSession):
        """测试获取对话的消息列表"""
        # 创建对话
        conv_dal = ConversationDal(db_session)
        conv_data = ConversationIn(app_id=1, title="消息列表测试", mode="chat", from_source="api")
        conv = await conv_dal.create_data(conv_data, user_id=1)
        
        # 创建多条消息
        msg_dal = MessageDal(db_session)
        messages = [
            {"role": "user", "content": "消息1"},
            {"role": "assistant", "content": "回复1"},
            {"role": "user", "content": "消息2"},
            {"role": "assistant", "content": "回复2"},
        ]
        
        for msg in messages:
            msg_data = MessageIn(
                conversation_id=conv["id"],
                conversation_uuid=conv["uuid"],
                app_id=1,
                role=msg["role"],
                content=msg["content"],
                from_source="api"
            )
            await msg_dal.create_data(msg_data)
        
        # 获取消息列表
        results, has_more = await msg_dal.get_conversation_messages(conv["id"])
        
        # 断言
        assert len(results) == 4
        assert results[0]["content"] == "消息1"
        assert results[1]["content"] == "回复1"
        assert has_more == False  # 只有4条消息，不应该有更多
    
    @pytest.mark.asyncio
    async def test_update_feedback(self, db_session: AsyncSession):
        """测试更新消息反馈"""
        # 创建对话和消息
        conv_dal = ConversationDal(db_session)
        conv_data = ConversationIn(app_id=1, title="反馈测试", mode="chat", from_source="api")
        conv = await conv_dal.create_data(conv_data, user_id=1)
        
        msg_dal = MessageDal(db_session)
        msg_data = MessageIn(
            conversation_id=conv["id"],
            conversation_uuid=conv["uuid"],
            app_id=1,
            role="assistant",
            content="测试回复",
            from_source="api"
        )
        created = await msg_dal.create_data(msg_data)
        msg_id = created["id"]
        
        # 添加反馈
        await msg_dal.update_feedback(
            message_id=msg_id,
            rating="like",
            content="很有帮助",
            user_id=1
        )
        
        # 验证
        result = await msg_dal.get_data(msg_id)
        assert result["feedback_rating"] == "like"
        assert result["feedback_content"] == "很有帮助"
        assert result["feedback_from_user_id"] == 1
        assert result["feedback_at"] is not None
    
    @pytest.mark.asyncio
    async def test_update_token_usage(self, db_session: AsyncSession):
        """测试更新 Token 使用统计"""
        # 创建对话和消息
        conv_dal = ConversationDal(db_session)
        conv_data = ConversationIn(app_id=1, title="Token测试", mode="chat", from_source="api")
        conv = await conv_dal.create_data(conv_data, user_id=1)
        
        msg_dal = MessageDal(db_session)
        msg_data = MessageIn(
            conversation_id=conv["id"],
            conversation_uuid=conv["uuid"],
            app_id=1,
            role="assistant",
            content="测试",
            from_source="api"
        )
        created = await msg_dal.create_data(msg_data)
        msg_id = created["id"]
        
        # 更新 Token 统计
        await msg_dal.update_token_usage(
            message_id=msg_id,
            prompt_tokens=100.0,
            completion_tokens=50.0,
            total_price=0.002,
            latency=123.45
        )
        
        # 验证
        result = await msg_dal.get_data(msg_id)
        assert result["message_tokens"] == 100.0
        assert result["answer_tokens"] == 50.0
        assert result["total_price"] == 0.002
        assert result["provider_response_latency"] == 123.45
    
    @pytest.mark.asyncio
    async def test_mark_as_error(self, db_session: AsyncSession):
        """测试标记消息为错误状态"""
        # 创建对话和消息
        conv_dal = ConversationDal(db_session)
        conv_data = ConversationIn(app_id=1, title="错误测试", mode="chat", from_source="api")
        conv = await conv_dal.create_data(conv_data, user_id=1)
        
        msg_dal = MessageDal(db_session)
        msg_data = MessageIn(
            conversation_id=conv["id"],
            conversation_uuid=conv["uuid"],
            app_id=1,
            role="assistant",
            content="",
            from_source="api"
        )
        created = await msg_dal.create_data(msg_data)
        msg_id = created["id"]
        
        # 标记为错误
        error_msg = "LLM API 调用失败"
        await msg_dal.mark_as_error(msg_id, error_msg)
        
        # 验证
        result = await msg_dal.get_data(msg_id)
        assert result["status"] == "error"
        assert result["error"] == error_msg


# Pytest fixtures 在同一目录的 conftest.py 中定义

