#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/11
# @File           : stream_event.py
# @IDE            : PyCharm
# @desc           : SSE 流式事件系统

from enum import Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class StreamEventType(str, Enum):
    """流式事件类型（参照 Dify）"""
    
    # === 消息事件 ===
    MESSAGE = "message"  # 消息增量
    MESSAGE_END = "message_end"  # 消息结束
    MESSAGE_REPLACE = "message_replace"  # 消息替换
    
    # === Agent 事件 ===
    AGENT_THOUGHT = "agent_thought"  # Agent 思考
    AGENT_MESSAGE = "agent_message"  # Agent 消息
    
    # === 工具事件 ===
    TOOL_CALL = "tool_call"  # 工具调用开始
    TOOL_CALL_END = "tool_call_end"  # 工具调用结束
    
    # === 错误事件 ===
    ERROR = "error"  # 错误
    
    # === 生命周期事件 ===
    PING = "ping"  # 心跳
    DONE = "done"  # 完成
    
    # === RAG 事件 ===
    RETRIEVER_RESOURCES = "retriever_resources"  # 检索资源
    
    # === 文件事件 ===
    MESSAGE_FILE = "message_file"  # 文件消息
    
    # === Token 事件 ===
    TOKEN_USAGE = "token_usage"  # Token 使用统计


class StreamEvent(BaseModel):
    """
    流式事件基础模型
    """
    event: StreamEventType = Field(..., description="事件类型")
    data: Dict[str, Any] = Field(default_factory=dict, description="事件数据")
    conversation_id: Optional[str] = Field(None, description="对话 ID")
    message_id: Optional[str] = Field(None, description="消息 ID")
    created_at: float = Field(default_factory=lambda: datetime.now().timestamp(), description="创建时间戳")
    
    def to_sse_format(self) -> str:
        """
        转换为 SSE 格式
        
        Returns:
            str: SSE 格式字符串，如：
                event: message
                data: {"content": "Hello"}
                
        """
        import json
        
        lines = []
        lines.append(f"event: {self.event.value}")
        lines.append(f"data: {json.dumps(self.model_dump(), ensure_ascii=False)}")
        lines.append("")  # SSE 需要空行结束
        
        return "\n".join(lines)
    
    @classmethod
    def create_message_event(
        cls,
        content: str,
        conversation_id: str,
        message_id: str,
        role: str = "assistant",
        **kwargs
    ) -> "StreamEvent":
        """创建消息增量事件"""
        return cls(
            event=StreamEventType.MESSAGE,
            data={
                "content": content,
                "role": role,
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_message_end_event(
        cls,
        conversation_id: str,
        message_id: str,
        usage: Optional[Dict] = None,
        **kwargs
    ) -> "StreamEvent":
        """创建消息结束事件"""
        return cls(
            event=StreamEventType.MESSAGE_END,
            data={
                "usage": usage or {},
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_agent_thought_event(
        cls,
        thought: str,
        conversation_id: str,
        message_id: str,
        position: int,
        tool: Optional[str] = None,
        tool_input: Optional[Dict] = None,
        observation: Optional[str] = None,
        **kwargs
    ) -> "StreamEvent":
        """创建 Agent 思考事件"""
        return cls(
            event=StreamEventType.AGENT_THOUGHT,
            data={
                "thought": thought,
                "position": position,
                "tool": tool,
                "tool_input": tool_input,
                "observation": observation,
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_tool_call_event(
        cls,
        tool_name: str,
        tool_input: Dict,
        conversation_id: str,
        message_id: str,
        **kwargs
    ) -> "StreamEvent":
        """创建工具调用事件"""
        return cls(
            event=StreamEventType.TOOL_CALL,
            data={
                "tool_name": tool_name,
                "tool_input": tool_input,
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_tool_call_end_event(
        cls,
        tool_name: str,
        tool_output: Any,
        conversation_id: str,
        message_id: str,
        latency: Optional[float] = None,
        **kwargs
    ) -> "StreamEvent":
        """创建工具调用结束事件"""
        return cls(
            event=StreamEventType.TOOL_CALL_END,
            data={
                "tool_name": tool_name,
                "tool_output": tool_output,
                "latency": latency,
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_error_event(
        cls,
        error_message: str,
        error_code: Optional[str] = None,
        conversation_id: Optional[str] = None,
        message_id: Optional[str] = None,
        **kwargs
    ) -> "StreamEvent":
        """创建错误事件"""
        return cls(
            event=StreamEventType.ERROR,
            data={
                "error": error_message,
                "error_code": error_code,
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_retriever_resources_event(
        cls,
        resources: list,
        conversation_id: str,
        message_id: str,
        **kwargs
    ) -> "StreamEvent":
        """创建检索资源事件（RAG）"""
        return cls(
            event=StreamEventType.RETRIEVER_RESOURCES,
            data={
                "resources": resources,
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_message_file_event(
        cls,
        file_id: str,
        file_name: str,
        file_url: str,
        file_type: str,
        conversation_id: str,
        message_id: str,
        **kwargs
    ) -> "StreamEvent":
        """创建文件消息事件"""
        return cls(
            event=StreamEventType.MESSAGE_FILE,
            data={
                "file_id": file_id,
                "file_name": file_name,
                "file_url": file_url,
                "file_type": file_type,
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_token_usage_event(
        cls,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        conversation_id: str,
        message_id: str,
        **kwargs
    ) -> "StreamEvent":
        """创建 Token 使用统计事件"""
        return cls(
            event=StreamEventType.TOKEN_USAGE,
            data={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                **kwargs
            },
            conversation_id=conversation_id,
            message_id=message_id
        )
    
    @classmethod
    def create_ping_event(cls) -> "StreamEvent":
        """创建心跳事件"""
        return cls(
            event=StreamEventType.PING,
            data={"ping": "pong"}
        )
    
    @classmethod
    def create_done_event(
        cls,
        conversation_id: Optional[str] = None,
        message_id: Optional[str] = None
    ) -> "StreamEvent":
        """创建完成事件"""
        return cls(
            event=StreamEventType.DONE,
            data={"status": "done"},
            conversation_id=conversation_id,
            message_id=message_id
        )


class StreamEventGenerator:
    """
    流式事件生成器
    用于简化 SSE 流式响应的生成
    """
    
    def __init__(self, conversation_id: str, message_id: str):
        self.conversation_id = conversation_id
        self.message_id = message_id
    
    async def yield_message(self, content: str, **kwargs) -> str:
        """生成消息增量事件"""
        event = StreamEvent.create_message_event(
            content=content,
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_message_end(self, usage: Optional[Dict] = None, **kwargs) -> str:
        """生成消息结束事件"""
        event = StreamEvent.create_message_end_event(
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            usage=usage,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_agent_thought(
        self,
        thought: str,
        position: int,
        tool: Optional[str] = None,
        tool_input: Optional[Dict] = None,
        observation: Optional[str] = None,
        **kwargs
    ) -> str:
        """生成 Agent 思考事件"""
        event = StreamEvent.create_agent_thought_event(
            thought=thought,
            position=position,
            tool=tool,
            tool_input=tool_input,
            observation=observation,
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_tool_call(self, tool_name: str, tool_input: Dict, **kwargs) -> str:
        """生成工具调用事件"""
        event = StreamEvent.create_tool_call_event(
            tool_name=tool_name,
            tool_input=tool_input,
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_tool_call_end(
        self,
        tool_name: str,
        tool_output: Any,
        latency: Optional[float] = None,
        **kwargs
    ) -> str:
        """生成工具调用结束事件"""
        event = StreamEvent.create_tool_call_end_event(
            tool_name=tool_name,
            tool_output=tool_output,
            latency=latency,
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_error(self, error_message: str, error_code: Optional[str] = None, **kwargs) -> str:
        """生成错误事件"""
        event = StreamEvent.create_error_event(
            error_message=error_message,
            error_code=error_code,
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_retriever_resources(self, resources: list, **kwargs) -> str:
        """生成检索资源事件（RAG）"""
        event = StreamEvent.create_retriever_resources_event(
            resources=resources,
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_message_file(
        self,
        file_id: str,
        file_name: str,
        file_url: str,
        file_type: str,
        **kwargs
    ) -> str:
        """生成文件消息事件"""
        event = StreamEvent.create_message_file_event(
            file_id=file_id,
            file_name=file_name,
            file_url=file_url,
            file_type=file_type,
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_token_usage(
        self,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        **kwargs
    ) -> str:
        """生成 Token 使用统计事件"""
        event = StreamEvent.create_token_usage_event(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            conversation_id=self.conversation_id,
            message_id=self.message_id,
            **kwargs
        )
        return event.to_sse_format()
    
    async def yield_done(self) -> str:
        """生成完成事件"""
        event = StreamEvent.create_done_event(
            conversation_id=self.conversation_id,
            message_id=self.message_id
        )
        return event.to_sse_format()


# ==================== 示例用法 ====================

async def example_stream_generator():
    """
    示例：如何使用 StreamEventGenerator
    """
    generator = StreamEventGenerator(
        conversation_id="conv-123",
        message_id="msg-456"
    )
    
    # 1. 发送消息增量
    yield await generator.yield_message("Hello, ")
    yield await generator.yield_message("World!")
    
    # 2. 发送 Agent 思考
    yield await generator.yield_agent_thought(
        thought="I need to search for information",
        position=1,
        tool="search",
        tool_input={"query": "latest news"}
    )
    
    # 3. 发送工具调用
    yield await generator.yield_tool_call(
        tool_name="search",
        tool_input={"query": "latest news"}
    )
    
    # 4. 发送工具调用结束
    yield await generator.yield_tool_call_end(
        tool_name="search",
        tool_output={"results": ["news1", "news2"]},
        latency=123.45
    )
    
    # 5. 发送 Token 统计
    yield await generator.yield_token_usage(
        prompt_tokens=100,
        completion_tokens=50,
        total_tokens=150
    )
    
    # 6. 发送消息结束
    yield await generator.yield_message_end(
        usage={"prompt_tokens": 100, "completion_tokens": 50}
    )
    
    # 7. 发送完成事件
    yield await generator.yield_done()

