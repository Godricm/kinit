#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 2.0
# @Create Time    : 2026/01/11
# @File           : chat_service.py
# @IDE            : PyCharm
# @desc           : 对话服务（v2.0 重构版，参照 Dify 架构）

import json
import uuid
from typing import AsyncIterator, List, Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime
from loguru import logger

from core.model_runtime import LLMClient, Message as LLMMessage
from core.model_runtime.client_factory import LLMClientFactory
from .. import crud, models
from ..schemas import chat, conversation
from ..utils.encryption import get_encrypter
from ..utils.stream_event import StreamEvent, StreamEventGenerator, StreamEventType
from core.exception import CustomException
from utils import status


class ChatService:
    """
    对话服务 v2.0
    
    主要改进：
    1. 支持 UUID 标识符
    2. 使用新的事件系统（StreamEvent）
    3. 支持 Agent 思考链记录
    4. 支持费用和性能追踪
    5. 支持多模式（chat/agent/workflow/completion）
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.encrypter = get_encrypter()
    
    def _get_llm_client(self, provider_type: str, config_encrypted: str, provider_config: dict) -> LLMClient:
        """
        获取 LLM 客户端（使用工厂模式）
        
        支持的提供商类型：
        - openai: OpenAI GPT系列
        - anthropic: Anthropic Claude系列
        - qwen: 阿里云通义千问
        - glm: 智谱AI ChatGLM
        - moonshot: 月之暗面 Kimi
        - yi: 零一万物 Yi
        - deepseek: 深度求索 DeepSeek
        - mistral: Mistral AI
        - ollama: Ollama本地部署
        
        :param provider_type: 提供商类型
        :param config_encrypted: 加密的配置字符串
        :param provider_config: 提供商配置（用于覆盖）
        """
        config = self.encrypter.decrypt_config(config_encrypted)
        
        try:
            return LLMClientFactory.create_client(
                provider_type=provider_type,
                api_key=config.get("api_key", provider_config.get("api_key")),
                base_url=config.get("base_url", provider_config.get("base_url")),
                organization_id=config.get("organization_id")  # OpenAI特有参数
            )
        except ValueError as e:
            raise CustomException(str(e), code=status.HTTP_ERROR)
    
    async def _get_or_create_conversation(
        self,
        app_id: int,
        conversation_id: Optional[int],
        user_id: int,
        message: str,
        mode: str = "chat",
        model_provider: Optional[str] = None,
        model_id: Optional[str] = None,
        system_instruction: Optional[str] = None
    ) -> models.Conversation:
        """获取或创建对话"""
        if conversation_id:
            # 查询现有对话
            result = await self.db.execute(
                select(models.Conversation).where(models.Conversation.id == conversation_id)
            )
            conv = result.scalar_one_or_none()
            if not conv:
                raise CustomException("对话不存在", code=status.HTTP_404)
            return conv
        else:
            # 创建新对话
            conv = models.Conversation(
                uuid=str(uuid.uuid4()),
                app_id=app_id,
                user_id=user_id,
                title=message[:50],  # 使用前50个字符作为标题
                mode=mode,
                from_source="api",
                model_provider=model_provider,
                model_id=model_id,
                system_instruction=system_instruction,
                status="normal",
                dialogue_count=0
            )
            self.db.add(conv)
            await self.db.flush()
            await self.db.refresh(conv)
            return conv
    
    async def _create_message(
        self,
        conversation_id: int,
        conversation_uuid: str,
        from_source: str,
        role: str,
        content: str,
        model_provider: Optional[str] = None,
        model_id: Optional[str] = None,
        **kwargs
    ) -> models.Message:
        """创建消息"""
        msg = models.Message(
            uuid=str(uuid.uuid4()),
            conversation_id=conversation_id,
            conversation_uuid=conversation_uuid,
            role=role,
            content=content,
            from_source=from_source,
            model_provider=model_provider,
            model_id=model_id,
            status="normal",
            **kwargs
        )
        self.db.add(msg)
        await self.db.flush()
        await self.db.refresh(msg)
        return msg
    
    async def _update_conversation_after_message(
        self,
        conversation_id: int,
        message_id: int
    ):
        """消息后更新对话（不提交，由调用者统一提交）"""
        await self.db.execute(
            update(models.Conversation)
            .where(models.Conversation.id == conversation_id)
            .values(
                last_message_id=message_id,
                dialogue_count=models.Conversation.dialogue_count + 1
            )
        )
    
    async def _handle_no_provider_response_json(
        self,
        request: chat.ChatRequest,
        user_id: int,
        reason: str = "应用未配置模型提供商"
    ) -> Dict:
        """
        处理没有提供商时的响应（JSON格式）
        
        :param request: 聊天请求
        :param user_id: 用户ID
        :param reason: 未配置的原因
        :return: JSON格式的响应数据
        """
        # 创建或获取对话
        conv = await self._get_or_create_conversation(
            app_id=request.app_id,
            conversation_id=request.conversation_id,
            user_id=user_id,
            message=request.message,
            mode="chat",
            model_provider="none",
            model_id="none",
            system_instruction=None
        )
        
        # 保存用户消息
        user_msg = await self._create_message(
            conversation_id=conv.id,
            conversation_uuid=conv.uuid,
            from_source=conv.from_source,
            role="user",
            content=request.message,
            model_provider="none",
            model_id="none"
        )
        
        # 创建助手消息（默认回复）
        default_reply = f"抱歉，{reason}。请先在应用配置中选择模型提供商和模型。"
        assistant_msg = await self._create_message(
            conversation_id=conv.id,
            conversation_uuid=conv.uuid,
            from_source=conv.from_source,
            role="assistant",
            content=default_reply,
            model_provider="none",
            model_id="none"
        )
        
        # 更新对话
        await self._update_conversation_after_message(conv.id, assistant_msg.id)
        
        # 在 commit 之前保存需要返回的值
        conv_id = conv.id
        conv_uuid = conv.uuid
        msg_id = assistant_msg.id
        msg_uuid = assistant_msg.uuid
        
        # 提交所有更改
        await self.db.commit()
        
        # 返回JSON格式响应
        return {
            "conversation_id": conv_id,
            "conversation_uuid": conv_uuid,
            "message_id": msg_id,
            "message_uuid": msg_uuid,
            "content": default_reply,
            "finish_reason": "stop",
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "latency_ms": 0
            }
        }
    
    async def _handle_no_provider_response(
        self,
        request: chat.ChatRequest,
        user_id: int,
        reason: str = "应用未配置模型提供商"
    ) -> AsyncIterator[str]:
        """
        处理没有提供商时的响应
        
        :param request: 聊天请求
        :param user_id: 用户ID
        :param reason: 未配置的原因
        :return: SSE 格式的事件流
        """
        # 创建或获取对话
        conv = await self._get_or_create_conversation(
            app_id=request.app_id,
            conversation_id=request.conversation_id,
            user_id=user_id,
            message=request.message,
            mode="chat",
            model_provider="none",
            model_id="none",
            system_instruction=None
        )
        
        # 保存用户消息
        user_msg = await self._create_message(
            conversation_id=conv.id,
            conversation_uuid=conv.uuid,
            from_source=conv.from_source,
            role="user",
            content=request.message,
            model_provider="none",
            model_id="none"
        )
        
        # 创建助手消息（默认回复）
        default_reply = f"抱歉，{reason}。请先在应用配置中选择模型提供商和模型。"
        assistant_msg = await self._create_message(
            conversation_id=conv.id,
            conversation_uuid=conv.uuid,
            from_source=conv.from_source,
            role="assistant",
            content=default_reply,
            model_provider="none",
            model_id="none"
        )
        
        # 更新对话
        await self._update_conversation_after_message(conv.id, assistant_msg.id)
        
        # 提交所有更改
        await self.db.commit()
        
        # 返回 SSE 格式响应
        event_generator = StreamEventGenerator(
            conversation_id=conv.uuid,
            message_id=assistant_msg.uuid
        )
        
        if request.stream:
            # 流式返回
            yield await event_generator.yield_message(default_reply)
            yield await event_generator.yield_message_end(usage={
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "latency_ms": 0
            })
            yield await event_generator.yield_done()
        else:
            # 非流式返回 JSON 格式
            response_data = {
                "conversation_id": conv.id,
                "conversation_uuid": conv.uuid,
                "message_id": assistant_msg.id,
                "message_uuid": assistant_msg.uuid,
                "content": default_reply,
                "finish_reason": "stop",
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "latency_ms": 0
                }
            }
            yield json.dumps(response_data, ensure_ascii=False)
    
    async def chat_json(
        self,
        request: chat.ChatRequest,
        user_id: int,
        provider_config: dict = None
    ) -> Dict:
        """
        处理聊天请求（JSON格式响应）
        
        :param request: 聊天请求
        :param user_id: 用户ID
        :param provider_config: 提供商配置（用于覆盖）
        :return: JSON格式的响应数据
        """
        start_time = datetime.now()
        rag_sources = []  # 初始化 RAG 引用来源
        
        # === 1. 获取应用信息 ===
        app = await crud.AppDal(self.db).get_data(request.app_id)
        if app.status != "published":
            raise CustomException("应用未发布，无法使用", code=status.HTTP_ERROR)
        
        # === 2. 获取提供商信息 ===
        provider_id = app.config.get("provider_id")
        if not provider_id:
            # 没有配置提供商，返回默认回复
            return await self._handle_no_provider_response_json(request, user_id)
        
        provider = await crud.ProviderDal(self.db).get_data(provider_id)
        if not provider.is_valid:
            # 提供商无效，返回默认回复
            return await self._handle_no_provider_response_json(request, user_id, reason="提供商无效，请检查配置")
        
        # 立即获取 provider 的所有需要属性，避免后续事务关闭后访问
        provider_type = provider.type
        provider_config_encrypted = provider.config_encrypted
        
        # 立即获取 app 的所有配置，避免后续事务关闭后访问
        app_config = app.config or {}
        model_id = app_config.get("model_id", "gpt-3.5-turbo")
        temperature = app_config.get("temperature", 0.7)
        max_tokens = app_config.get("max_tokens")
        dataset_ids = app_config.get("dataset_ids", [])
        rag_top_k = app_config.get("rag_top_k", 4)
        rag_score_threshold = app_config.get("rag_score_threshold", 0.7)
        
        # === 3. 创建或获取对话 ===
        system_prompt = request.system_prompt or app_config.get("system_prompt")
        
        conv = await self._get_or_create_conversation(
            app_id=request.app_id,
            conversation_id=request.conversation_id,
            user_id=user_id,
            message=request.message,
            mode="chat",
            model_provider=provider_type,
            model_id=model_id,
            system_instruction=system_prompt
        )
        
        # === 4. 保存用户消息 ===
        user_msg = await self._create_message(
            conversation_id=conv.id,
            conversation_uuid=conv.uuid,
            from_source=conv.from_source,
            role="user",
            content=request.message,
            model_provider=provider_type,
            model_id=model_id
        )
        
        # 在 commit 之前获取需要的 ID，避免事务关闭后访问
        conv_id = conv.id
        conv_uuid = conv.uuid
        conv_from_source = conv.from_source
        
        # === 5. RAG 检索（如果应用配置了知识库）===
        rag_context = ""
        
        if dataset_ids:
            try:
                from apps.rag.services.retrieval_service import RetrievalService
                from apps.rag.crud.dataset import DatasetDal
                from application import settings
                
                # 从第一个知识库获取 Embedding 配置
                dataset_dal = DatasetDal(self.db)
                first_dataset = await dataset_dal.get_data(dataset_ids[0], v_schema=None, v_return_none=True)
                
                if first_dataset and first_dataset.embedding_config:
                    embed_config = first_dataset.embedding_config
                    embedding_provider = embed_config.get('provider', 'openai')
                    embedding_model = embed_config.get('model') or embed_config.get('model_id')
                    embedding_api_key = embed_config.get('api_key')
                    embedding_base_url = embed_config.get('api_base')
                else:
                    embedding_provider = getattr(settings, 'EMBEDDING_PROVIDER', 'openai')
                    embedding_model = None
                    embedding_api_key = getattr(settings, 'OPENAI_API_KEY', None)
                    embedding_base_url = getattr(settings, 'OPENAI_BASE_URL', None)
                
                # 从知识库获取检索配置（优先使用第一个知识库的配置）
                retrieval_config = (first_dataset.retrieval_config or {}) if first_dataset else {}
                rag_strategy = retrieval_config.get("strategy", "vector")
                rag_bm25_weight = retrieval_config.get("bm25_weight", 0.3)
                rag_rerank_enabled = retrieval_config.get("rerank_enabled", False)
                rag_rerank_model = retrieval_config.get("rerank_model", None)
                
                retrieval_service = RetrievalService(self.db)
                rag_results = await retrieval_service.retrieve(
                    dataset_ids=dataset_ids,
                    query=request.message,
                    top_k=rag_top_k,
                    score_threshold=rag_score_threshold,
                    embedding_provider=embedding_provider,
                    embedding_model=embedding_model,
                    embedding_api_key=embedding_api_key,
                    embedding_base_url=embedding_base_url,
                    qdrant_host=getattr(settings, 'QDRANT_HOST', 'localhost'),
                    qdrant_port=getattr(settings, 'QDRANT_PORT', 6333),
                    strategy=rag_strategy,
                    bm25_weight=rag_bm25_weight,
                    rerank_enabled=rag_rerank_enabled,
                    rerank_model=rag_rerank_model
                )
                
                if rag_results:
                    rag_context = retrieval_service.format_retrieval_context(rag_results)
                    # 提取引用来源信息用于前端显示
                    for result in rag_results:
                        source = {
                            "dataset_name": result.get("dataset_name", "未知知识库"),
                            "document_name": result.get("document_name", "未知文档"),
                            "score": round(result.get("score", 0), 3),
                            "content": result.get("payload", {}).get("content", "")[:200]
                        }
                        rag_sources.append(source)
                    logger.info(f"RAG检索成功，找到 {len(rag_results)} 条相关文档")
            except Exception as e:
                logger.error(f"RAG检索失败: {str(e)}")
                # RAG失败不影响对话流程，继续执行
        
        # === 6. 获取历史消息 ===
        history_result = await self.db.execute(
            select(models.Message)
            .where(models.Message.conversation_id == conv_id)
            .order_by(models.Message.create_datetime)
            .limit(20)  # 保留最近20条消息
        )
        history_messages = history_result.scalars().all()
        
        # === 7. 构建消息列表 ===
        messages: List[LLMMessage] = []
        
        # 添加系统提示词
        if system_prompt:
            if rag_context:
                enhanced_system_prompt = f"""{system_prompt}

## 知识库参考信息

以下是从知识库中检索到的相关信息，请基于这些信息回答用户问题。如果参考信息与用户问题相关，请优先使用参考信息；如果不相关，则使用你的通用知识回答。

{rag_context}

---

请根据以上参考信息，结合用户的问题进行回答。"""
                messages.append(LLMMessage(role="system", content=enhanced_system_prompt))
            else:
                messages.append(LLMMessage(role="system", content=system_prompt))
        elif rag_context:
            rag_system_prompt = f"""请基于以下从知识库中检索到的信息回答用户问题：

{rag_context}

---

请根据以上参考信息，结合用户的问题进行回答。"""
            messages.append(LLMMessage(role="system", content=rag_system_prompt))
        
        # 添加历史消息
        for msg in history_messages[:-1]:
            messages.append(LLMMessage(role=msg.role, content=msg.content))
        
        # 添加当前用户消息
        messages.append(LLMMessage(role="user", content=request.message))
        
        # === 8. 创建助手消息（占位） ===
        assistant_msg = await self._create_message(
            conversation_id=conv_id,
            conversation_uuid=conv_uuid,
            from_source=conv_from_source,
            role="assistant",
            content="",  # 初始为空
            model_provider=provider_type,
            model_id=model_id
        )
        
        assistant_msg_id = assistant_msg.id
        assistant_msg_uuid = assistant_msg.uuid
        
        # === 9. 调用 LLM（非流式） ===
        client = self._get_llm_client(provider_type, provider_config_encrypted, provider_config or {})
        accumulated_content = ""
        finish_reason = None
        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0
        
        print(f"[DEBUG] 开始调用LLM: provider_type={provider_type}, model_id={model_id}")
        
        try:
            async for chunk in client.chat_completion(
                messages=messages,
                model=model_id,
                temperature=request.temperature or temperature,
                max_tokens=request.max_tokens or max_tokens,
                stream=False  # JSON模式始终非流式
            ):
                print(f"[DEBUG] 收到chunk: {chunk}")
                logger.info(f"[chat_json] 收到chunk: {chunk}")
                
                # 非流式响应处理
                # Ollama使用OpenAI兼容格式，所以统一使用choices处理
                if "choices" in chunk:
                    # OpenAI / Ollama / 其他兼容OpenAI格式的provider
                    choices = chunk.get("choices", [])
                    if choices:
                        accumulated_content = choices[0].get("message", {}).get("content", "")
                        finish_reason = choices[0].get("finish_reason")
                        if "usage" in chunk:
                            usage = chunk["usage"]
                            prompt_tokens = usage.get("prompt_tokens", 0)
                            completion_tokens = usage.get("completion_tokens", 0)
                            total_tokens = usage.get("total_tokens", 0)
                
                elif provider_type == "anthropic":
                    # Anthropic专用格式
                    content_blocks = chunk.get("content", [])
                    if content_blocks:
                        accumulated_content = "".join([
                            block.get("text", "") for block in content_blocks
                            if block.get("type") == "text"
                        ])
                    finish_reason = chunk.get("stop_reason", "stop")
                    if "usage" in chunk:
                        usage = chunk["usage"]
                        prompt_tokens = usage.get("input_tokens", 0)
                        completion_tokens = usage.get("output_tokens", 0)
                        total_tokens = prompt_tokens + completion_tokens
                
                else:
                    # 其他provider的通用处理（直接content字段）
                    print(f"[DEBUG] 使用通用处理器: provider={provider_type}")
                    logger.info(f"[chat_json] 使用通用处理器: provider={provider_type}")
                    if "content" in chunk:
                        accumulated_content = chunk.get("content", "")
                    elif "message" in chunk and isinstance(chunk["message"], dict):
                        accumulated_content = chunk["message"].get("content", "")
                    finish_reason = chunk.get("finish_reason", "stop")
                
                break  # 非流式只返回一次
            
            print(f"[DEBUG] LLM调用完成: accumulated_content长度={len(accumulated_content)}")
            logger.info(f"[chat_json] accumulated_content={accumulated_content}, finish_reason={finish_reason}")
            
            # === 10. 计算性能指标 ===
            end_time = datetime.now()
            latency = (end_time - start_time).total_seconds() * 1000  # 转换为毫秒
            
            # === 11. 更新助手消息 ===
            await self.db.execute(
                update(models.Message)
                .where(models.Message.id == assistant_msg_id)
                .values(
                    content=accumulated_content,
                    message_tokens=prompt_tokens,
                    answer_tokens=completion_tokens,
                    provider_response_latency=latency,
                    status="normal"
                )
            )
            
            # === 12. 更新对话 ===
            await self._update_conversation_after_message(conv_id, assistant_msg_id)
            
            # 提交所有数据库操作
            await self.db.commit()
            
            # === 13. 返回JSON格式响应 ===
            response_data = {
                "conversation_id": conv_id,
                "conversation_uuid": conv_uuid,
                "message_id": assistant_msg_id,
                "message_uuid": assistant_msg_uuid,
                "content": accumulated_content,
                "finish_reason": finish_reason,
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": total_tokens if total_tokens else prompt_tokens + completion_tokens,
                    "latency_ms": latency
                },
                "sources": rag_sources  # RAG 引用来源
            }
            print(f"[DEBUG] chat_json 返回数据: content_length={len(accumulated_content)}, content={accumulated_content[:100] if accumulated_content else 'EMPTY'}")
            return response_data
        
        except Exception as e:
            # === 错误处理 ===
            try:
                await self.db.execute(
                    update(models.Message)
                    .where(models.Message.id == assistant_msg_id)
                    .values(
                        status="error",
                        error=str(e)
                    )
                )
                await self.db.commit()
            except Exception as db_error:
                logger.error(f"更新消息错误状态失败: {db_error}")
                await self.db.rollback()
            
            raise CustomException(f"LLM调用失败: {str(e)}", code=status.HTTP_ERROR)
    
    async def chat_stream(
        self,
        request: chat.ChatRequest,
        user_id: int,
        provider_config: dict = None
    ) -> AsyncIterator[str]:
        """
        处理聊天请求（v2.0 升级版）
        
        :param request: 聊天请求
        :param user_id: 用户ID
        :param provider_config: 提供商配置（用于覆盖）
        :return: SSE 格式的事件流
        """
        start_time = datetime.now()
        rag_sources = []  # 初始化 RAG 引用来源
        
        # === 1. 获取应用信息 ===
        app = await crud.AppDal(self.db).get_data(request.app_id)
        if app.status != "published":
            raise CustomException("应用未发布，无法使用", code=status.HTTP_ERROR)
        
        # === 2. 获取提供商信息 ===
        provider_id = app.config.get("provider_id")
        if not provider_id:
            # 没有配置提供商，返回默认回复
            async for event in self._handle_no_provider_response(request, user_id):
                yield event
            return
        
        provider = await crud.ProviderDal(self.db).get_data(provider_id)
        if not provider.is_valid:
            # 提供商无效，返回默认回复
            async for event in self._handle_no_provider_response(request, user_id, reason="提供商无效，请检查配置"):
                yield event
            return
        
        # 立即获取 provider 的所有需要属性，避免后续事务关闭后访问
        provider_type = provider.type
        provider_config_encrypted = provider.config_encrypted
        
        # 立即获取 app 的所有配置，避免后续事务关闭后访问
        app_config = app.config or {}
        model_id = app_config.get("model_id", "gpt-3.5-turbo")
        temperature = app_config.get("temperature", 0.7)
        max_tokens = app_config.get("max_tokens")
        dataset_ids = app_config.get("dataset_ids", [])
        rag_top_k = app_config.get("rag_top_k", 4)
        rag_score_threshold = app_config.get("rag_score_threshold", 0.7)
        
        # === 3. 创建或获取对话 ===
        system_prompt = request.system_prompt or app_config.get("system_prompt")
        
        conv = await self._get_or_create_conversation(
                app_id=request.app_id,
            conversation_id=request.conversation_id,
            user_id=user_id,
            message=request.message,
            mode="chat",
            model_provider=provider_type,
            model_id=model_id,
            system_instruction=system_prompt
        )
        
        # === 4. 保存用户消息 ===
        user_msg = await self._create_message(
            conversation_id=conv.id,
            conversation_uuid=conv.uuid,
            from_source=conv.from_source,
            role="user",
            content=request.message,
            model_provider=provider_type,
            model_id=model_id
        )
        
        # 在 commit 之前获取需要的 ID，避免事务关闭后访问
        conv_id = conv.id
        conv_uuid = conv.uuid
        conv_from_source = conv.from_source
        
        # === 5. RAG 检索（如果应用配置了知识库）===
        rag_context = ""
        
        if dataset_ids:
            try:
                from apps.rag.services.retrieval_service import RetrievalService
                from apps.rag.crud.dataset import DatasetDal
                from application import settings
                
                # 从第一个知识库获取 Embedding 配置
                dataset_dal = DatasetDal(self.db)
                first_dataset = await dataset_dal.get_data(dataset_ids[0], v_schema=None, v_return_none=True)
                
                if first_dataset and first_dataset.embedding_config:
                    embed_config = first_dataset.embedding_config
                    embedding_provider = embed_config.get('provider', 'openai')
                    embedding_model = embed_config.get('model') or embed_config.get('model_id')
                    embedding_api_key = embed_config.get('api_key')
                    embedding_base_url = embed_config.get('api_base')
                else:
                    embedding_provider = getattr(settings, 'EMBEDDING_PROVIDER', 'openai')
                    embedding_model = None
                    embedding_api_key = getattr(settings, 'OPENAI_API_KEY', None)
                    embedding_base_url = getattr(settings, 'OPENAI_BASE_URL', None)
                
                # 从知识库获取检索配置（优先使用第一个知识库的配置）
                retrieval_config = (first_dataset.retrieval_config or {}) if first_dataset else {}
                rag_strategy = retrieval_config.get("strategy", "vector")
                rag_bm25_weight = retrieval_config.get("bm25_weight", 0.3)
                rag_rerank_enabled = retrieval_config.get("rerank_enabled", False)
                rag_rerank_model = retrieval_config.get("rerank_model", None)
                
                retrieval_service = RetrievalService(self.db)
                rag_results = await retrieval_service.retrieve(
                    dataset_ids=dataset_ids,
                    query=request.message,
                    top_k=rag_top_k,
                    score_threshold=rag_score_threshold,
                    embedding_provider=embedding_provider,
                    embedding_model=embedding_model,
                    embedding_api_key=embedding_api_key,
                    embedding_base_url=embedding_base_url,
                    qdrant_host=getattr(settings, 'QDRANT_HOST', 'localhost'),
                    qdrant_port=getattr(settings, 'QDRANT_PORT', 6333),
                    strategy=rag_strategy,
                    bm25_weight=rag_bm25_weight,
                    rerank_enabled=rag_rerank_enabled,
                    rerank_model=rag_rerank_model
                )
                
                if rag_results:
                    rag_context = retrieval_service.format_retrieval_context(rag_results)
                    # 提取引用来源信息用于前端显示
                    for result in rag_results:
                        source = {
                            "dataset_name": result.get("dataset_name", "未知知识库"),
                            "document_name": result.get("document_name", "未知文档"),
                            "score": round(result.get("score", 0), 3),
                            "content": result.get("payload", {}).get("content", "")[:200]
                        }
                        rag_sources.append(source)
                    logger.info(f"RAG检索成功，找到 {len(rag_results)} 条相关文档")
            except Exception as e:
                logger.error(f"RAG检索失败: {str(e)}")
                # RAG失败不影响对话流程，继续执行
        
        # === 6. 获取历史消息 ===
        history_result = await self.db.execute(
            select(models.Message)
            .where(models.Message.conversation_id == conv_id)
            .order_by(models.Message.create_datetime)
            .limit(20)  # 保留最近20条消息
        )
        history_messages = history_result.scalars().all()
        
        # === 7. 构建消息列表 ===
        messages: List[LLMMessage] = []
        
        # 添加系统提示词
        if system_prompt:
            # 如果有RAG上下文，增强系统提示词
            if rag_context:
                enhanced_system_prompt = f"""{system_prompt}

## 知识库参考信息

以下是从知识库中检索到的相关信息，请基于这些信息回答用户问题。如果参考信息与用户问题相关，请优先使用参考信息；如果不相关，则使用你的通用知识回答。

{rag_context}

---

请根据以上参考信息，结合用户的问题进行回答。"""
                messages.append(LLMMessage(role="system", content=enhanced_system_prompt))
            else:
                messages.append(LLMMessage(role="system", content=system_prompt))
        elif rag_context:
            # 如果没有系统提示词但有RAG上下文，创建一个包含RAG上下文的系统提示词
            rag_system_prompt = f"""请基于以下从知识库中检索到的信息回答用户问题：

{rag_context}

---

请根据以上参考信息，结合用户的问题进行回答。"""
            messages.append(LLMMessage(role="system", content=rag_system_prompt))
        
        # 添加历史消息（排除刚保存的用户消息，因为会在下面添加）
        for msg in history_messages[:-1]:
            messages.append(LLMMessage(role=msg.role, content=msg.content))
        
        # 添加当前用户消息
        messages.append(LLMMessage(role="user", content=request.message))
        
        # === 8. 创建助手消息（占位） ===
        assistant_msg = await self._create_message(
            conversation_id=conv_id,
            conversation_uuid=conv_uuid,
            from_source=conv_from_source,
            role="assistant",
            content="",  # 初始为空，流式填充
            model_provider=provider_type,
            model_id=model_id
        )
        
        # 在 commit 之前获取助手消息的 ID 和 UUID
        assistant_msg_id = assistant_msg.id
        assistant_msg_uuid = assistant_msg.uuid
        
        # 先不commit，等LLM调用完成后再commit
        # 这样可以避免事务关闭的问题
        
        # === 9. 初始化事件生成器 ===
        event_generator = StreamEventGenerator(
            conversation_id=conv_uuid,
            message_id=assistant_msg_uuid
        )
        
        # === 9. 调用 LLM ===
        client = self._get_llm_client(provider_type, provider_config_encrypted, provider_config or {})
        accumulated_content = ""
        finish_reason = None
        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0
        
        try:
            # 流式响应始终使用 stream=True
            async for chunk in client.chat_completion(
                messages=messages,
                model=model_id,
                temperature=request.temperature or temperature,
                max_tokens=request.max_tokens or max_tokens,
                stream=True  # 流式接口始终使用流式
            ):
                # === 流式响应解析 ===
                from core.model_runtime.client_factory import LLMClientFactory
                
                delta_content = ""
                
                # OpenAI兼容格式（包括：OpenAI, Qwen, GLM, Moonshot, Yi, DeepSeek, Mistral, Ollama）
                if provider_type in LLMClientFactory.OPENAI_COMPATIBLE_PROVIDERS:
                    choices = chunk.get("choices", [])
                    if choices:
                        delta = choices[0].get("delta", {})
                        delta_content = delta.get("content", "")
                        finish_reason = choices[0].get("finish_reason")
                        
                        # 提取 token 使用量
                        if "usage" in chunk:
                            usage = chunk["usage"]
                            prompt_tokens = usage.get("prompt_tokens", 0)
                            completion_tokens = usage.get("completion_tokens", 0)
                            total_tokens = usage.get("total_tokens", 0)
                
                # Anthropic专用格式
                elif provider_type == "anthropic":
                    if chunk.get("type") == "content_block_delta":
                        delta_content = chunk.get("delta", {}).get("text", "")
                    elif chunk.get("type") == "message_stop":
                        finish_reason = "stop"
                    elif chunk.get("type") == "message_delta":
                        if "usage" in chunk:
                            completion_tokens = chunk["usage"].get("output_tokens", 0)
                    elif chunk.get("type") == "message_start":
                        if "message" in chunk and "usage" in chunk["message"]:
                            prompt_tokens = chunk["message"]["usage"].get("input_tokens", 0)
                
                # 未知provider的回退逻辑
                else:
                    logger.warning(f"未知的provider类型: {provider_type}，尝试使用通用解析")
                    if "choices" in chunk:
                        choices = chunk.get("choices", [])
                        if choices and "delta" in choices[0]:
                            delta_content = choices[0]["delta"].get("content", "")
                
                # 发送消息增量事件
                if delta_content:
                    accumulated_content += delta_content
                    yield await event_generator.yield_message(delta_content)
        
            # === 10. 计算性能指标 ===
            end_time = datetime.now()
            latency = (end_time - start_time).total_seconds() * 1000  # 转换为毫秒
            
            # === 11. 更新助手消息 ===
            await self.db.execute(
                update(models.Message)
                .where(models.Message.id == assistant_msg_id)
                .values(
                    content=accumulated_content,
                    message_tokens=prompt_tokens,
                    answer_tokens=completion_tokens,
                    provider_response_latency=latency,
                    status="normal"
                )
            )
            
            # === 12. 更新对话 ===
            await self._update_conversation_after_message(conv_id, assistant_msg_id)
            
            # 现在一次性 commit 所有数据库操作
            await self.db.commit()
            
            # === 发送 Token 使用统计 ===
            yield await event_generator.yield_token_usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens if total_tokens else prompt_tokens + completion_tokens
            )
            
            # === 发送消息结束事件 ===
            yield await event_generator.yield_message_end(
                usage={
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": total_tokens if total_tokens else prompt_tokens + completion_tokens,
                    "latency_ms": latency
                }
            )
            
            # === 发送完成事件 ===
            yield await event_generator.yield_done()
        
        except Exception as e:
            # === 错误处理 ===
            # 使用新的事务更新消息状态
            try:
                await self.db.execute(
                    update(models.Message)
                    .where(models.Message.id == assistant_msg_id)
                    .values(
                        status="error",
                        error=str(e)
                    )
                )
                await self.db.commit()
            except Exception as db_error:
                logger.error(f"更新消息错误状态失败: {db_error}")
                await self.db.rollback()
            
            # 发送错误事件
            yield await event_generator.yield_error(
                error_message=str(e),
                error_code="LLM_ERROR"
            )
            raise
    
    async def add_feedback(
        self,
        message_id: int,
        feedback_data: conversation.MessageFeedbackIn,
        user_id: int
    ) -> Dict:
        """
        添加消息反馈
        
        :param message_id: 消息 ID
        :param feedback_data: 反馈数据
        :param user_id: 用户 ID
        :return: 更新结果
        """
        result = await self.db.execute(
            update(models.Message)
            .where(models.Message.id == message_id)
            .values(
                feedback_rating=feedback_data.rating,
                feedback_content=feedback_data.content,
                feedback_from_user_id=user_id,
                feedback_at=datetime.now()
            )
        )
        await self.db.commit()
        
        return {
            "message": "反馈已保存",
            "rating": feedback_data.rating
        }
    
    async def add_annotation(
        self,
        message_id: int,
        annotation_data: conversation.MessageAnnotationIn,
        user_id: int
    ) -> models.MessageAnnotation:
        """
        添加消息注释
        
        :param message_id: 消息 ID（INT）
        :param annotation_data: 注释数据
        :param user_id: 用户 ID
        :return: 注释对象
        """
        # 查询消息和对话
        result = await self.db.execute(
            select(models.Message, models.Conversation)
            .join(models.Conversation, models.Message.conversation_id == models.Conversation.id)
            .where(models.Message.id == message_id)
        )
        row = result.first()
        if not row:
            raise CustomException("消息不存在", code=status.HTTP_404)
        message, conversation = row
        
        # 创建注释
        annotation = models.MessageAnnotation(
            app_id=conversation.app_id,
            conversation_id=message.conversation_uuid,
            message_id=message.uuid,
            question=annotation_data.question,
            content=annotation_data.content,
            account_id=user_id,
            hit_count=0
        )
        self.db.add(annotation)
        
        # 更新消息的 annotation_id
        await self.db.execute(
            update(models.Message)
            .where(models.Message.id == message_id)
            .values(annotation_id=annotation.id)
        )
        
        await self.db.commit()
        await self.db.refresh(annotation)
        
        return annotation
