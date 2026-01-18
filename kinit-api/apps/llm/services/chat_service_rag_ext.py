#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : chat_service_rag_ext.py
# @IDE            : PyCharm
# @desc           : Chat Service RAG扩展（增强对话功能）

from typing import AsyncIterator, List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from loguru import logger

from apps.rag.services.rag_service import RAGIntegrationService
from apps.rag.models import Dataset
from ..utils.stream_event import StreamEvent, StreamEventType


class ChatServiceRAGExtension:
    """
    Chat Service RAG扩展
    为对话服务添加RAG增强能力
    """
    
    def __init__(self, db: AsyncSession):
        """
        初始化RAG扩展
        
        Args:
            db: 数据库会话
        """
        self.db = db
        self.rag_service = RAGIntegrationService(db)
    
    async def is_rag_enabled(self, app_id: int) -> tuple[bool, Optional[int]]:
        """
        检查应用是否启用RAG
        
        Args:
            app_id: 应用ID
            
        Returns:
            tuple: (是否启用, 知识库ID)
        """
        from apps.llm import crud
        
        try:
            app = await crud.AppDal(self.db).get_data(app_id)
            app_config = app.config or {}
            
            # 检查是否配置了知识库
            dataset_id = app_config.get("dataset_id")
            if dataset_id:
                # 验证知识库是否存在
                result = await self.db.execute(
                    select(Dataset).where(Dataset.id == dataset_id)
                )
                dataset = result.scalar_one_or_none()
                return (dataset is not None, dataset_id)
            
            return (False, None)
        except Exception as e:
            logger.error(f"检查RAG状态失败: {str(e)}")
            return (False, None)
    
    async def chat_with_rag_stream(
        self,
        app_id: int,
        dataset_id: int,
        query: str,
        chat_history: Optional[List[tuple]] = None,
        conversation_uuid: Optional[str] = None,
        message_uuid: Optional[str] = None,
        llm_provider: str = "openai",
        llm_model: str = "gpt-4o-mini",
        llm_api_key: Optional[str] = None,
        llm_base_url: Optional[str] = None,
        custom_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncIterator[str]:
        """
        基于RAG的流式对话
        
        Args:
            app_id: 应用ID
            dataset_id: 知识库ID
            query: 用户查询
            chat_history: 对话历史
            conversation_uuid: 对话UUID
            message_uuid: 消息UUID
            llm_provider: LLM提供商
            llm_model: LLM模型
            llm_api_key: LLM API密钥
            llm_base_url: LLM Base URL
            custom_prompt: 自定义提示词
            
        Yields:
            str: SSE事件流
        """
        try:
            start_time = datetime.now()
            full_content = ""
            source_documents = []
            
            # 1. 发送开始事件
            yield StreamEvent.create_message_start_event(
                conversation_uuid=conversation_uuid,
                message_uuid=message_uuid
            ).to_sse()
            
            # 2. 执行RAG查询
            async for chunk in self.rag_service.chat_with_rag(
                dataset_id=dataset_id,
                query=query,
                chat_history=chat_history,
                stream=True,
                llm_provider=llm_provider,
                llm_model=llm_model,
                llm_api_key=llm_api_key,
                llm_base_url=llm_base_url,
                custom_prompt=custom_prompt,
                **kwargs
            ):
                chunk_type = chunk.get("type")
                chunk_data = chunk.get("data", {})
                
                if chunk_type == "content":
                    # 流式内容
                    content = chunk_data.get("content", "")
                    full_content += content
                    
                    # 发送消息内容事件
                    yield StreamEvent(
                        event_type=StreamEventType.MESSAGE,
                        data={
                            "content": content,
                            "role": "assistant"
                        },
                        conversation_uuid=conversation_uuid,
                        message_uuid=message_uuid
                    ).to_sse()
                
                elif chunk_type == "source_documents":
                    # 来源文档
                    source_documents = chunk_data.get("documents", [])
                
                elif chunk_type == "error":
                    # 错误处理
                    error_msg = chunk_data.get("message", "未知错误")
                    yield StreamEvent.create_error_event(
                        error_msg,
                        conversation_uuid=conversation_uuid,
                        message_uuid=message_uuid
                    ).to_sse()
                    return
            
            # 3. 计算用量
            latency_ms = (datetime.now() - start_time).total_seconds() * 1000
            
            # 4. 发送Token用量事件
            yield StreamEvent(
                event_type=StreamEventType.TOKEN_USAGE,
                data={
                    "prompt_tokens": 0,  # RAG模式暂不统计
                    "completion_tokens": len(full_content),
                    "total_tokens": len(full_content)
                },
                conversation_uuid=conversation_uuid,
                message_uuid=message_uuid
            ).to_sse()
            
            # 5. 发送来源文档事件（如果有）
            if source_documents:
                yield StreamEvent(
                    event_type="source_documents",
                    data={"sources": source_documents},
                    conversation_uuid=conversation_uuid,
                    message_uuid=message_uuid
                ).to_sse()
            
            # 6. 发送结束事件
            yield StreamEvent.create_message_end_event(
                conversation_uuid=conversation_uuid,
                message_uuid=message_uuid,
                usage={
                    "prompt_tokens": 0,
                    "completion_tokens": len(full_content),
                    "total_tokens": len(full_content),
                    "latency_ms": latency_ms
                }
            ).to_sse()
            
            logger.info(f"RAG流式对话完成: app_id={app_id}, dataset_id={dataset_id}, latency_ms={latency_ms:.2f}")
            
        except Exception as e:
            logger.error(f"RAG流式对话失败: {str(e)}", exc_info=True)
            yield StreamEvent.create_error_event(
                f"RAG查询失败: {str(e)}",
                conversation_uuid=conversation_uuid,
                message_uuid=message_uuid
            ).to_sse()
    
    async def chat_with_rag_json(
        self,
        app_id: int,
        dataset_id: int,
        query: str,
        chat_history: Optional[List[tuple]] = None,
        llm_provider: str = "openai",
        llm_model: str = "gpt-4o-mini",
        llm_api_key: Optional[str] = None,
        llm_base_url: Optional[str] = None,
        custom_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        基于RAG的JSON格式对话
        
        Returns:
            {
                "content": str,
                "source_documents": List[Dict],
                "usage": Dict
            }
        """
        try:
            start_time = datetime.now()
            full_content = ""
            source_documents = []
            
            # 执行RAG查询（非流式）
            async for chunk in self.rag_service.chat_with_rag(
                dataset_id=dataset_id,
                query=query,
                chat_history=chat_history,
                stream=False,
                llm_provider=llm_provider,
                llm_model=llm_model,
                llm_api_key=llm_api_key,
                llm_base_url=llm_base_url,
                custom_prompt=custom_prompt,
                **kwargs
            ):
                chunk_type = chunk.get("type")
                chunk_data = chunk.get("data", {})
                
                if chunk_type == "answer":
                    full_content = chunk_data.get("content", "")
                elif chunk_type == "source_documents":
                    source_documents = chunk_data.get("documents", [])
                elif chunk_type == "error":
                    raise Exception(chunk_data.get("message", "RAG查询失败"))
            
            latency_ms = (datetime.now() - start_time).total_seconds() * 1000
            
            return {
                "content": full_content,
                "source_documents": source_documents,
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": len(full_content),
                    "total_tokens": len(full_content),
                    "latency_ms": latency_ms
                }
            }
            
        except Exception as e:
            logger.error(f"RAG JSON对话失败: {str(e)}")
            raise
    
    async def get_relevant_documents(
        self,
        dataset_id: int,
        query: str,
        k: int = 4
    ) -> List[Dict[str, Any]]:
        """
        获取相关文档（用于调试/展示）
        
        Args:
            dataset_id: 知识库ID
            query: 查询文本
            k: 返回结果数量
            
        Returns:
            List[Dict]: 相关文档列表
        """
        return await self.rag_service.search_documents(
            dataset_id=dataset_id,
            query=query,
            k=k
        )


# ============ 使用示例 ============

"""
在 chat_service.py 中集成 RAG：

from .chat_service_rag_ext import ChatServiceRAGExtension

class ChatService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.encrypter = get_encrypter()
        self.rag_ext = ChatServiceRAGExtension(db)  # 初始化RAG扩展
    
    async def chat_stream(self, request: chat.ChatRequest, user_id: int, provider_config: dict = None):
        # 检查是否启用RAG
        rag_enabled, dataset_id = await self.rag_ext.is_rag_enabled(request.app_id)
        
        if rag_enabled and dataset_id:
            # 使用RAG模式
            async for event in self.rag_ext.chat_with_rag_stream(
                app_id=request.app_id,
                dataset_id=dataset_id,
                query=request.query,
                chat_history=...,  # 从数据库加载
                llm_provider=provider_type,
                llm_model=model_id,
                llm_api_key=config.get("api_key"),
                llm_base_url=config.get("base_url"),
                custom_prompt=app.config.get("prompt_content")
            ):
                yield event
        else:
            # 使用普通模式（原有逻辑）
            ...
"""








