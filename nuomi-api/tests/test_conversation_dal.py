#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 ConversationDal v2.0
"""

import pytest
import uuid as uuid_lib
from sqlalchemy.ext.asyncio import AsyncSession
from apps.llm.crud import ConversationDal
from apps.llm.schemas import ConversationIn, ConversationUpdate
from apps.llm.models import Conversation


class TestConversationDal:
    """ConversationDal 单元测试"""
    
    @pytest.mark.asyncio
    async def test_create_conversation(self, db_session: AsyncSession):
        """测试创建对话"""
        dal = ConversationDal(db_session)
        
        # 准备数据
        data = ConversationIn(
            app_id=1,
            title="测试对话",
            mode="chat",
            from_source="api",
            model_provider="openai",
            model_id="gpt-3.5-turbo"
        )
        
        # 创建对话
        result = await dal.create_data(data, user_id=1)
        
        # 断言
        assert result is not None
        assert result["title"] == "测试对话"
        assert result["mode"] == "chat"
        assert result["from_source"] == "api"
        assert result["model_provider"] == "openai"
        assert result["uuid"] is not None
        assert result["dialogue_count"] == 0
    
    @pytest.mark.asyncio
    async def test_get_by_uuid(self, db_session: AsyncSession):
        """测试通过 UUID 获取对话"""
        dal = ConversationDal(db_session)
        
        # 创建对话
        data = ConversationIn(
            app_id=1,
            title="UUID测试",
            mode="chat",
            from_source="api"
        )
        created = await dal.create_data(data, user_id=1)
        conv_uuid = created["uuid"]
        
        # 通过 UUID 获取
        result = await dal.get_by_uuid(conv_uuid)
        
        # 断言
        assert result is not None
        assert result["uuid"] == conv_uuid
        assert result["title"] == "UUID测试"
    
    @pytest.mark.asyncio
    async def test_increment_dialogue_count(self, db_session: AsyncSession):
        """测试增加对话轮数"""
        dal = ConversationDal(db_session)
        
        # 创建对话
        data = ConversationIn(
            app_id=1,
            title="轮数测试",
            mode="chat",
            from_source="api"
        )
        created = await dal.create_data(data, user_id=1)
        conv_id = created["id"]
        
        # 增加轮数
        await dal.increment_dialogue_count(conv_id)
        
        # 验证
        result = await dal.get_data(conv_id)
        assert result["dialogue_count"] == 1
        
        # 再次增加
        await dal.increment_dialogue_count(conv_id)
        result = await dal.get_data(conv_id)
        assert result["dialogue_count"] == 2
    
    @pytest.mark.asyncio
    async def test_update_summary(self, db_session: AsyncSession):
        """测试更新对话摘要"""
        dal = ConversationDal(db_session)
        
        # 创建对话
        data = ConversationIn(
            app_id=1,
            title="摘要测试",
            mode="chat",
            from_source="api"
        )
        created = await dal.create_data(data, user_id=1)
        conv_id = created["id"]
        
        # 更新摘要
        summary = "这是一个关于技术的对话"
        await dal.update_summary(conv_id, summary)
        
        # 验证
        result = await dal.get_data(conv_id)
        assert result["summary"] == summary
    
    @pytest.mark.asyncio
    async def test_pin_conversation(self, db_session: AsyncSession):
        """测试置顶对话"""
        dal = ConversationDal(db_session)
        
        # 创建对话
        data = ConversationIn(
            app_id=1,
            title="置顶测试",
            mode="chat",
            from_source="api"
        )
        created = await dal.create_data(data, user_id=1)
        conv_id = created["id"]
        
        # 置顶
        await dal.pin_conversation(conv_id, True)
        result = await dal.get_data(conv_id)
        assert result["is_pinned"] == 1
        
        # 取消置顶
        await dal.pin_conversation(conv_id, False)
        result = await dal.get_data(conv_id)
        assert result["is_pinned"] == 0
    
    @pytest.mark.asyncio
    async def test_get_user_conversations(self, db_session: AsyncSession):
        """测试获取用户对话列表"""
        dal = ConversationDal(db_session)
        
        # 创建多个对话
        for i in range(5):
            data = ConversationIn(
                app_id=1,
                title=f"对话 {i}",
                mode="chat" if i % 2 == 0 else "agent",
                from_source="api"
            )
            await dal.create_data(data, user_id=1)
        
        # 获取所有对话
        results = await dal.get_user_conversations(user_id=1)
        assert len(results) >= 5
        
        # 按模式过滤
        chat_results = await dal.get_user_conversations(user_id=1, mode="chat")
        assert len(chat_results) >= 3
        
        # 分页
        page1 = await dal.get_user_conversations(user_id=1, limit=2, offset=0)
        assert len(page1) == 2
        
        page2 = await dal.get_user_conversations(user_id=1, limit=2, offset=2)
        assert len(page2) == 2


# Pytest fixtures
@pytest.fixture
async def db_session():
    """创建测试数据库会话"""
    # 这里需要根据你的项目配置来创建测试数据库会话
    # 示例：
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=True)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        # 创建表（需要导入 Base）
        # await Base.metadata.create_all(engine)
        yield session
        # await session.rollback()

