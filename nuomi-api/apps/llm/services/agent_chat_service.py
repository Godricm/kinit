#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : agent_chat_service.py
# @IDE            : PyCharm
# @desc           : Agent对话服务

import json
import uuid
from typing import AsyncIterator, List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from loguru import logger

from core.model_runtime import LLMClient
from core.model_runtime.client_factory import LLMClientFactory
from .. import crud, models
from ..schemas import chat
from ..utils.encryption import get_encrypter
from ..utils.stream_event import StreamEvent as LLMStreamEvent, StreamEventGenerator
from ..agents import (
    AgentOrchestrator, AgentConfig, AgentType, StreamEvent as AgentStreamEvent
)
from ..tools import ToolManager
from core.exception import CustomException
from utils import status


class AgentLLMClientWrapper:
    """
    Agent LLM 客户端包装器
    
    将现有的 LLMClient 包装为 Agent 系统需要的接口
    """
    
    def __init__(self, llm_client: LLMClient, model: str = None):
        self.llm_client = llm_client
        self.model = model
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        model: str = None
    ) -> str:
        """
        调用 LLM 获取完成响应
        
        Args:
            messages: 消息列表
            temperature: 温度
            model: 模型ID
            
        Returns:
            LLM 响应文本
        """
        from core.model_runtime import Message as LLMMessage
        
        # 转换消息格式
        llm_messages = [
            LLMMessage(role=msg["role"], content=msg["content"])
            for msg in messages
        ]
        
        # 调用 LLM
        response = await self.llm_client.complete(
            messages=llm_messages,
            model=model or self.model,
            temperature=temperature
        )
        
        return response.content
    
    async def chat_completion_with_functions(
        self,
        messages: List[Dict[str, Any]],
        functions: List[Dict[str, Any]],
        temperature: float = 0.7,
        model: str = None
    ) -> Dict[str, Any]:
        """
        调用 LLM 获取 Function Calling 响应
        
        Args:
            messages: 消息列表
            functions: 函数定义列表
            temperature: 温度
            model: 模型ID
            
        Returns:
            包含 content 和可能的 tool_calls 的响应
        """
        from core.model_runtime import Message as LLMMessage
        
        # 转换消息格式（处理 tool 角色和 tool_calls）
        llm_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            # 处理 tool 角色消息
            if role == "tool":
                # 将 tool 响应转换为 user 消息
                llm_messages.append(LLMMessage(
                    role="user",
                    content=f"[Tool Response] {content}"
                ))
            elif role == "assistant" and msg.get("tool_calls"):
                # 处理包含 tool_calls 的 assistant 消息
                tool_calls = msg.get("tool_calls", [])
                tool_text = ""
                for tc in tool_calls:
                    func = tc.get("function", {})
                    tool_text += f"[Calling {func.get('name')}]: {func.get('arguments')}\n"
                llm_messages.append(LLMMessage(
                    role="assistant",
                    content=tool_text or "(Calling tools...)"
                ))
            else:
                llm_messages.append(LLMMessage(
                    role=role,
                    content=content or ""
                ))
        
        # 调用 LLM（带 function calling）
        try:
            response = await self.llm_client.complete_with_functions(
                messages=llm_messages,
                model=model or self.model,
                temperature=temperature,
                functions=functions
            )
            
            # 解析响应
            if hasattr(response, 'tool_calls') and response.tool_calls:
                return {
                    "content": response.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        }
                        for tc in response.tool_calls
                    ]
                }
            else:
                return {
                    "content": response.content
                }
        except NotImplementedError:
            # 如果 LLM 不支持 function calling，回退到普通调用
            response = await self.llm_client.complete(
                messages=llm_messages,
                model=model or self.model,
                temperature=temperature
            )
            return {"content": response.content}


class AgentChatService:
    """
    Agent 对话服务
    
    处理 Agent 模式的对话请求，支持：
    - ReAct 推理链
    - Function Calling
    - Plan-and-Solve
    - Reflection
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.encrypter = get_encrypter()
    
    def _get_llm_client(self, provider_type: str, config_encrypted: str) -> LLMClient:
        """获取 LLM 客户端"""
        config = self.encrypter.decrypt_config(config_encrypted)
        
        return LLMClientFactory.create_client(
            provider_type=provider_type,
            api_key=config.get("api_key"),
            base_url=config.get("base_url")
        )
    
    async def agent_chat_stream(
        self,
        request: chat.ChatRequest,
        user_id: int,
        agent_type: str = "react",
        tools: List[str] = None,
        max_iterations: int = 10
    ) -> AsyncIterator[str]:
        """
        Agent 模式对话（流式响应）
        
        Args:
            request: 聊天请求
            user_id: 用户ID
            agent_type: Agent类型 (react/function_calling/plan_solve/reflection)
            tools: 启用的工具列表
            max_iterations: 最大迭代次数
            
        Yields:
            SSE 格式的事件流
        """
        start_time = datetime.now()
        
        # === 1. 获取应用信息 ===
        app = await crud.AppDal(self.db).get_data(request.app_id)
        if app.status != "published":
            raise CustomException("应用未发布，无法使用", code=status.HTTP_ERROR)
        
        # === 2. 获取提供商信息 ===
        app_config = app.config or {}
        provider_id = app_config.get("provider_id")
        
        if not provider_id:
            yield self._format_sse_event("error", {"error": "应用未配置模型提供商"})
            return
        
        provider = await crud.ProviderDal(self.db).get_data(provider_id)
        if not provider.is_valid:
            yield self._format_sse_event("error", {"error": "模型提供商无效"})
            return
        
        # 获取配置
        provider_type = provider.type
        provider_config_encrypted = provider.config_encrypted
        model_id = app_config.get("model_id", "gpt-3.5-turbo")
        temperature = app_config.get("temperature", 0.7)
        system_prompt = request.system_prompt or app_config.get("system_prompt", "")
        
        # Agent 配置（可从应用配置或请求参数获取）
        agent_config_from_app = app_config.get("agent_config", {})
        final_agent_type = agent_type or agent_config_from_app.get("agent_type", "react")
        final_tools = tools or agent_config_from_app.get("tools", [])
        final_max_iterations = max_iterations or agent_config_from_app.get("max_iterations", 10)
        
        # === 3. 创建或获取对话 ===
        conv = await self._get_or_create_conversation(
            app_id=request.app_id,
            conversation_id=request.conversation_id,
            user_id=user_id,
            message=request.message,
            mode="agent"
        )
        
        # === 4. 保存用户消息 ===
        user_msg = await self._create_message(
            conversation_id=conv.id,
            conversation_uuid=conv.uuid,
            role="user",
            content=request.message
        )
        
        # 发送消息创建事件
        yield self._format_sse_event("message_start", {
            "conversation_id": conv.id,
            "conversation_uuid": conv.uuid,
            "message_id": user_msg.id,
            "message_uuid": user_msg.uuid
        })
        
        # === 5. 获取历史消息 ===
        history = await self._get_conversation_history(conv.id)
        
        # 添加系统提示
        if system_prompt:
            history.insert(0, {"role": "system", "content": system_prompt})
        
        # === 6. 初始化 Agent ===
        try:
            llm_client = self._get_llm_client(provider_type, provider_config_encrypted)
            llm_wrapper = AgentLLMClientWrapper(llm_client, model_id)
            
            tool_manager = ToolManager()
            tool_manager.load_builtin_tools()
            
            if final_tools:
                tool_manager.set_enabled_tools(final_tools)
            
            # 创建 Agent 配置
            agent_config = AgentConfig(
                agent_type=AgentType(final_agent_type),
                max_iterations=final_max_iterations,
                tools=final_tools,
                temperature=temperature,
                model=model_id
            )
            
            orchestrator = AgentOrchestrator(llm_wrapper, tool_manager)
            
            # === 7. 运行 Agent ===
            assistant_content = ""
            thoughts = []
            
            async for event in orchestrator.run(
                query=request.message,
                conversation_id=conv.uuid,
                message_id=str(user_msg.id),
                conversation_history=history,
                config=agent_config
            ):
                # 转换 Agent 事件为 SSE 事件
                if event.event == "agent_thought":
                    thought_data = event.data
                    thoughts.append(thought_data)
                    
                    # 保存思考记录到数据库
                    await self._save_agent_thought(
                        message_id=user_msg.id,  # 暂时关联到用户消息
                        thought_data=thought_data
                    )
                    
                    yield self._format_sse_event("agent_thought", thought_data)
                
                elif event.event == "tool_call_start":
                    yield self._format_sse_event("tool_call_start", event.data)
                
                elif event.event == "tool_call_end":
                    yield self._format_sse_event("tool_call_end", event.data)
                
                elif event.event == "message":
                    content = event.data.get("content", "")
                    is_final = event.data.get("is_final", False)
                    
                    if is_final:
                        assistant_content = content
                    
                    yield self._format_sse_event("message", {
                        "content": content,
                        "is_final": is_final
                    })
                
                elif event.event == "plan_created":
                    yield self._format_sse_event("plan_created", event.data)
                
                elif event.event == "initial_response":
                    yield self._format_sse_event("initial_response", event.data)
                
                elif event.event == "reflection":
                    yield self._format_sse_event("reflection", event.data)
                
                elif event.event == "error":
                    yield self._format_sse_event("error", event.data)
                
                elif event.event == "done":
                    # 保存助手消息
                    assistant_msg = await self._create_message(
                        conversation_id=conv.id,
                        conversation_uuid=conv.uuid,
                        role="assistant",
                        content=assistant_content
                    )
                    
                    # 更新思考记录的 message_id
                    await self._update_thoughts_message_id(thoughts, assistant_msg.id)
                    
                    # 计算耗时
                    duration = (datetime.now() - start_time).total_seconds()
                    
                    yield self._format_sse_event("done", {
                        "message_id": assistant_msg.id,
                        "message_uuid": assistant_msg.uuid,
                        "total_iterations": event.data.get("total_iterations", 0),
                        "total_tokens": event.data.get("total_tokens", 0),
                        "duration_seconds": duration
                    })
            
            await self.db.commit()
            
        except Exception as e:
            logger.error(f"Agent 执行失败: {str(e)}")
            await self.db.rollback()
            yield self._format_sse_event("error", {"error": str(e)})
    
    async def _get_or_create_conversation(
        self,
        app_id: int,
        conversation_id: Optional[int],
        user_id: int,
        message: str,
        mode: str = "agent"
    ) -> models.Conversation:
        """获取或创建对话"""
        if conversation_id:
            result = await self.db.execute(
                select(models.Conversation).where(
                    models.Conversation.id == conversation_id
                )
            )
            conv = result.scalar_one_or_none()
            if not conv:
                raise CustomException("对话不存在", code=status.HTTP_404)
            return conv
        
        # 创建新对话
        conv = models.Conversation(
            uuid=str(uuid.uuid4()),
            app_id=app_id,
            user_id=user_id,
            name=message[:50],
            mode=mode,
            from_source="api"
        )
        self.db.add(conv)
        await self.db.flush()
        return conv
    
    async def _create_message(
        self,
        conversation_id: int,
        conversation_uuid: str,
        role: str,
        content: str
    ) -> models.Message:
        """创建消息"""
        msg = models.Message(
            uuid=str(uuid.uuid4()),
            conversation_id=conversation_id,
            conversation_uuid=conversation_uuid,
            from_source="api",
            role=role,
            content=content
        )
        self.db.add(msg)
        await self.db.flush()
        return msg
    
    async def _get_conversation_history(
        self,
        conversation_id: int,
        limit: int = 20
    ) -> List[Dict[str, str]]:
        """获取对话历史"""
        result = await self.db.execute(
            select(models.Message)
            .where(models.Message.conversation_id == conversation_id)
            .order_by(models.Message.id.desc())
            .limit(limit)
        )
        messages = result.scalars().all()
        
        history = []
        for msg in reversed(messages):
            history.append({
                "role": msg.role,
                "content": msg.content
            })
        
        return history
    
    async def _save_agent_thought(
        self,
        message_id: int,
        thought_data: Dict[str, Any]
    ) -> None:
        """保存 Agent 思考记录"""
        thought = models.MessageAgentThought(
            uuid=thought_data.get("thought_id", str(uuid.uuid4())),
            message_id=message_id,
            position=thought_data.get("position", 0),
            thought=thought_data.get("thought", ""),
            tool=thought_data.get("tool_name"),
            tool_input=json.dumps(thought_data.get("tool_input", {}), ensure_ascii=False) if thought_data.get("tool_input") else None,
            observation=thought_data.get("observation"),
            latency=thought_data.get("latency_ms", 0) / 1000,  # 转换为秒
            tokens=thought_data.get("tokens_used", 0)
        )
        self.db.add(thought)
        await self.db.flush()
    
    async def _update_thoughts_message_id(
        self,
        thoughts: List[Dict[str, Any]],
        message_id: int
    ) -> None:
        """更新思考记录的 message_id"""
        # 这里的实现依赖于 thoughts 中包含 thought_id
        for thought in thoughts:
            thought_id = thought.get("thought_id")
            if thought_id:
                result = await self.db.execute(
                    select(models.MessageAgentThought).where(
                        models.MessageAgentThought.uuid == thought_id
                    )
                )
                thought_record = result.scalar_one_or_none()
                if thought_record:
                    thought_record.message_id = message_id
        
        await self.db.flush()
    
    def _format_sse_event(self, event_type: str, data: Dict[str, Any]) -> str:
        """格式化 SSE 事件"""
        return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

