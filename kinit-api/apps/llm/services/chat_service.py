#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : chat_service.py
# @IDE            : PyCharm
# @desc           : 对话服务

import json
from typing import AsyncIterator, List
from sqlalchemy.ext.asyncio import AsyncSession
from core.model_runtime import LLMClient, Message as LLMMessage, OpenAIClient, AnthropicClient
from .. import crud, models
from ..schemas import chat, conversation, message as message_schema
from ..utils.encryption import get_encrypter
from core.exception import CustomException
from utils import status


class ChatService:
    """对话服务"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.encrypter = get_encrypter()
    
    def _get_llm_client(self, provider: models.LLMProvider, provider_config: dict) -> LLMClient:
        """获取 LLM 客户端"""
        config = self.encrypter.decrypt(provider.config_encrypted)
        
        if provider.type == "openai":
            return OpenAIClient(
                api_key=config.get("api_key", provider_config.get("api_key")),
                base_url=config.get("base_url", provider_config.get("base_url")),
                organization_id=config.get("organization_id")
            )
        elif provider.type == "anthropic":
            return AnthropicClient(
                api_key=config.get("api_key", provider_config.get("api_key")),
                base_url=config.get("base_url", provider_config.get("base_url"))
            )
        else:
            raise CustomException(f"不支持的提供商类型: {provider.type}", code=status.HTTP_ERROR)
    
    async def chat(
        self,
        request: chat.ChatRequest,
        user_id: int,
        provider_config: dict = None
    ) -> AsyncIterator[dict]:
        """
        处理聊天请求
        
        :param request: 聊天请求
        :param user_id: 用户ID
        :param provider_config: 提供商配置（用于覆盖）
        :return: 响应迭代器
        """
        # 获取应用信息
        app = await crud.AppDal(self.db).get_data(request.app_id)
        if app.status != "published":
            raise CustomException("应用未发布，无法使用", code=status.HTTP_ERROR)
        
        # 获取提供商信息
        provider_id = app.config.get("provider_id")
        if not provider_id:
            raise CustomException("应用未配置提供商", code=status.HTTP_ERROR)
        
        provider = await crud.ProviderDal(self.db).get_data(provider_id)
        if not provider.is_valid:
            raise CustomException("提供商无效，请检查配置", code=status.HTTP_ERROR)
        
        # 创建或获取对话
        if request.conversation_id:
            conv = await crud.ConversationDal(self.db).get_data(request.conversation_id)
        else:
            # 创建新对话
            conv_data = conversation.ConversationIn(
                app_id=request.app_id,
                title=request.message[:50]  # 使用前50个字符作为标题
            )
            conv = await crud.ConversationDal(self.db).create_data(conv_data, user_id)
            request.conversation_id = conv["id"]
        
        # 获取历史消息
        history_messages = await crud.MessageDal(self.db).get_conversation_messages(
            request.conversation_id
        )
        
        # 构建消息列表
        messages: List[LLMMessage] = []
        
        # 添加系统提示词
        if request.system_prompt:
            messages.append(LLMMessage(role="system", content=request.system_prompt))
        
        # 添加历史消息
        for msg in history_messages[-10:]:  # 只保留最近10条消息
            messages.append(LLMMessage(role=msg["role"], content=msg["content"]))
        
        # 添加当前用户消息
        messages.append(LLMMessage(role="user", content=request.message))
        
        # 保存用户消息
        user_msg = await crud.MessageDal(self.db).create_data(
            message_schema.MessageIn(
                conversation_id=request.conversation_id,
                role="user",
                content=request.message
            )
        )
        
        # 获取 LLM 客户端
        client = self._get_llm_client(provider, provider_config or {})
        model = app.config.get("model_id", "gpt-3.5-turbo")
        
        # 调用 LLM
        accumulated_content = ""
        finish_reason = None
        token_count = None
        
        async for chunk in client.chat_completion(
            messages=messages,
            model=model,
            temperature=request.temperature or app.config.get("temperature", 0.7),
            max_tokens=request.max_tokens or app.config.get("max_tokens"),
            stream=request.stream
        ):
            if request.stream:
                # SSE 流式响应
                delta_content = ""
                
                if provider.type == "openai":
                    choices = chunk.get("choices", [])
                    if choices:
                        delta = choices[0].get("delta", {})
                        delta_content = delta.get("content", "")
                        finish_reason = choices[0].get("finish_reason")
                        
                        # 提取 token 使用量
                        if "usage" in chunk:
                            token_count = chunk["usage"].get("total_tokens")
                
                elif provider.type == "anthropic":
                    if chunk.get("type") == "content_block_delta":
                        delta_content = chunk.get("delta", {}).get("text", "")
                    elif chunk.get("type") == "message_stop":
                        finish_reason = "stop"
                    elif chunk.get("type") == "message":
                        if "usage" in chunk:
                            token_count = chunk["usage"].get("input_tokens", 0) + chunk["usage"].get("output_tokens", 0)
                
                if delta_content:
                    accumulated_content += delta_content
                    yield {
                        "event": "message",
                        "data": json.dumps({
                            "content": delta_content,
                            "conversation_id": request.conversation_id,
                            "message_id": None  # 将在最后一条消息中返回
                        }, ensure_ascii=False)
                    }
            else:
                # 非流式响应
                if provider.type == "openai":
                    choices = chunk.get("choices", [])
                    if choices:
                        accumulated_content = choices[0].get("message", {}).get("content", "")
                        finish_reason = choices[0].get("finish_reason")
                        if "usage" in chunk:
                            token_count = chunk["usage"].get("total_tokens")
                
                elif provider.type == "anthropic":
                    content_blocks = chunk.get("content", [])
                    if content_blocks:
                        accumulated_content = "".join([
                            block.get("text", "") for block in content_blocks
                            if block.get("type") == "text"
                        ])
                    finish_reason = chunk.get("stop_reason", "stop")
                    if "usage" in chunk:
                        token_count = chunk["usage"].get("input_tokens", 0) + chunk["usage"].get("output_tokens", 0)
                
                break  # 非流式只返回一次
        
        # 保存助手消息
        assistant_msg = await crud.MessageDal(self.db).create_data(
            message_schema.MessageIn(
                conversation_id=request.conversation_id,
                role="assistant",
                content=accumulated_content,
                model=model,
                token_count=token_count
            )
        )
        
        # 更新对话的最后一条消息
        await crud.ConversationDal(self.db).update_last_message(
            request.conversation_id,
            assistant_msg["id"]
        )
        
        if request.stream:
            # 发送结束事件
            yield {
                "event": "done",
                "data": json.dumps({
                    "conversation_id": request.conversation_id,
                    "message_id": assistant_msg["id"],
                    "finish_reason": finish_reason,
                    "token_count": token_count
                }, ensure_ascii=False)
            }
        else:
            # 非流式直接返回
            yield {
                "conversation_id": request.conversation_id,
                "message_id": assistant_msg["id"],
                "content": accumulated_content,
                "finish_reason": finish_reason,
                "token_count": token_count
            }

