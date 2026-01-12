#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pytest 配置文件
提供测试 fixtures 和配置
"""

import pytest
import asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

# 测试数据库 URL（使用内存数据库）
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def engine():
    """创建测试数据库引擎"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False  # 设置为 True 可以看到 SQL 语句
    )
    
    # 创建所有表
    from db.db_base import Base
    from apps.llm import models  # 确保所有模型都被导入
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # 清理
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    """创建测试数据库会话"""
    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()  # 每个测试后回滚


@pytest.fixture
def sample_conversation_data():
    """示例对话数据"""
    return {
        "app_id": 1,
        "title": "测试对话",
        "mode": "chat",
        "from_source": "api",
        "model_provider": "openai",
        "model_id": "gpt-3.5-turbo"
    }


@pytest.fixture
def sample_message_data():
    """示例消息数据"""
    return {
        "app_id": 1,
        "role": "user",
        "content": "你好，这是一条测试消息",
        "from_source": "api"
    }


@pytest.fixture
def sample_feedback_data():
    """示例反馈数据"""
    return {
        "rating": "like",
        "content": "非常有帮助！"
    }


@pytest.fixture
def sample_annotation_data():
    """示例注释数据"""
    return {
        "question": "用户的原始问题",
        "content": "改进后的更好回答"
    }


# 异步测试辅助函数
@pytest.fixture
def anyio_backend():
    """设置 anyio 后端为 asyncio"""
    return "asyncio"

