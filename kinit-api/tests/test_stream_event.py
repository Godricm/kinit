#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 StreamEvent 事件系统
"""

import pytest
import json
from apps.llm.utils.stream_event import (
    StreamEvent,
    StreamEventType,
    StreamEventGenerator
)


class TestStreamEvent:
    """StreamEvent 单元测试"""
    
    def test_create_message_event(self):
        """测试创建消息增量事件"""
        event = StreamEvent.create_message_event(
            content="Hello",
            conversation_id="conv-123",
            message_id="msg-456",
            role="assistant"
        )
        
        assert event.event == StreamEventType.MESSAGE
        assert event.data["content"] == "Hello"
        assert event.data["role"] == "assistant"
        assert event.conversation_id == "conv-123"
        assert event.message_id == "msg-456"
    
    def test_create_message_end_event(self):
        """测试创建消息结束事件"""
        usage = {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150
        }
        
        event = StreamEvent.create_message_end_event(
            conversation_id="conv-123",
            message_id="msg-456",
            usage=usage
        )
        
        assert event.event == StreamEventType.MESSAGE_END
        assert event.data["usage"] == usage
    
    def test_create_agent_thought_event(self):
        """测试创建 Agent 思考事件"""
        event = StreamEvent.create_agent_thought_event(
            thought="I need to search",
            position=1,
            tool="search",
            tool_input={"query": "test"},
            observation="Found results",
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        assert event.event == StreamEventType.AGENT_THOUGHT
        assert event.data["thought"] == "I need to search"
        assert event.data["position"] == 1
        assert event.data["tool"] == "search"
        assert event.data["observation"] == "Found results"
    
    def test_create_tool_call_event(self):
        """测试创建工具调用事件"""
        event = StreamEvent.create_tool_call_event(
            tool_name="calculator",
            tool_input={"expression": "2+2"},
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        assert event.event == StreamEventType.TOOL_CALL
        assert event.data["tool_name"] == "calculator"
        assert event.data["tool_input"]["expression"] == "2+2"
    
    def test_create_error_event(self):
        """测试创建错误事件"""
        event = StreamEvent.create_error_event(
            error_message="API timeout",
            error_code="TIMEOUT",
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        assert event.event == StreamEventType.ERROR
        assert event.data["error"] == "API timeout"
        assert event.data["error_code"] == "TIMEOUT"
    
    def test_to_sse_format(self):
        """测试转换为 SSE 格式"""
        event = StreamEvent.create_message_event(
            content="Test",
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        sse_str = event.to_sse_format()
        
        # 验证格式
        assert "event: message" in sse_str
        assert "data: " in sse_str
        assert "\n\n" in sse_str  # SSE 需要空行结束
        
        # 验证可以解析 JSON
        lines = sse_str.strip().split('\n')
        data_line = [l for l in lines if l.startswith('data:')][0]
        data_json = data_line.split('data:', 1)[1].strip()
        data_obj = json.loads(data_json)
        
        assert data_obj["event"] == "message"
        assert data_obj["data"]["content"] == "Test"
    
    def test_create_token_usage_event(self):
        """测试创建 Token 使用统计事件"""
        event = StreamEvent.create_token_usage_event(
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        assert event.event == StreamEventType.TOKEN_USAGE
        assert event.data["prompt_tokens"] == 100
        assert event.data["completion_tokens"] == 50
        assert event.data["total_tokens"] == 150


class TestStreamEventGenerator:
    """StreamEventGenerator 单元测试"""
    
    @pytest.mark.asyncio
    async def test_yield_message(self):
        """测试生成消息增量事件"""
        generator = StreamEventGenerator(
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        sse_str = await generator.yield_message("Hello")
        
        assert "event: message" in sse_str
        assert "Hello" in sse_str
    
    @pytest.mark.asyncio
    async def test_yield_message_end(self):
        """测试生成消息结束事件"""
        generator = StreamEventGenerator(
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        usage = {"prompt_tokens": 100, "completion_tokens": 50}
        sse_str = await generator.yield_message_end(usage=usage)
        
        assert "event: message_end" in sse_str
        assert "prompt_tokens" in sse_str
    
    @pytest.mark.asyncio
    async def test_yield_agent_thought(self):
        """测试生成 Agent 思考事件"""
        generator = StreamEventGenerator(
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        sse_str = await generator.yield_agent_thought(
            thought="Thinking...",
            position=1,
            tool="search"
        )
        
        assert "event: agent_thought" in sse_str
        assert "Thinking" in sse_str
    
    @pytest.mark.asyncio
    async def test_yield_error(self):
        """测试生成错误事件"""
        generator = StreamEventGenerator(
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        sse_str = await generator.yield_error(
            error_message="Test error",
            error_code="TEST_ERR"
        )
        
        assert "event: error" in sse_str
        assert "Test error" in sse_str
    
    @pytest.mark.asyncio
    async def test_yield_done(self):
        """测试生成完成事件"""
        generator = StreamEventGenerator(
            conversation_id="conv-123",
            message_id="msg-456"
        )
        
        sse_str = await generator.yield_done()
        
        assert "event: done" in sse_str
        assert "status" in sse_str

