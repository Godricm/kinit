"""
LangChain 聊天客户端测试
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from core.model_runtime_langchain.chat_client import LangChainChatClient


class TestLangChainChatClient:
    """测试 LangChain 聊天客户端"""
    
    @pytest.mark.asyncio
    async def test_chat_basic(self):
        """测试基本聊天功能"""
        # Mock ChatModel
        mock_model = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = "Hello! How can I help you today?"
        mock_response.response_metadata = {
            "token_usage": {
                "prompt_tokens": 10,
                "completion_tokens": 8,
                "total_tokens": 18
            }
        }
        mock_model.ainvoke.return_value = mock_response
        
        # 创建客户端
        client = LangChainChatClient(mock_model)
        
        # 测试聊天
        messages = [{"role": "user", "content": "Hello"}]
        response = await client.chat(messages)
        
        assert response["content"] == "Hello! How can I help you today?"
        assert response["role"] == "assistant"
        assert response["usage"]["prompt_tokens"] == 10
        assert response["usage"]["completion_tokens"] == 8
        assert response["usage"]["total_tokens"] == 18
    
    @pytest.mark.asyncio
    async def test_chat_with_system_prompt(self):
        """测试带系统提示词的聊天"""
        mock_model = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = "I'm a helpful assistant."
        mock_response.response_metadata = {"token_usage": {"prompt_tokens": 15, "completion_tokens": 6, "total_tokens": 21}}
        mock_model.ainvoke.return_value = mock_response
        
        client = LangChainChatClient(mock_model)
        
        messages = [{"role": "user", "content": "Who are you?"}]
        response = await client.chat(messages, system_prompt="You are a helpful assistant.")
        
        assert response["content"] == "I'm a helpful assistant."
        # 验证 ainvoke 被调用了一次
        mock_model.ainvoke.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_chat_stream(self):
        """测试流式聊天"""
        mock_model = AsyncMock()
        
        # Mock 流式响应
        async def mock_astream(messages):
            chunks = [
                MagicMock(content="Hello"),
                MagicMock(content=" there"),
                MagicMock(content="!"),
            ]
            for chunk in chunks:
                yield chunk
        
        mock_model.astream = mock_astream
        
        client = LangChainChatClient(mock_model)
        
        messages = [{"role": "user", "content": "Hi"}]
        chunks = []
        async for chunk in client.chat_stream(messages):
            chunks.append(chunk["content"])
        
        assert chunks == ["Hello", " there", "!"]
    
    @pytest.mark.asyncio
    async def test_chat_anthropic_usage_format(self):
        """测试 Anthropic 格式的 usage"""
        mock_model = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = "Test response"
        mock_response.response_metadata = {
            "usage": {
                "input_tokens": 12,
                "output_tokens": 5
            }
        }
        mock_model.ainvoke.return_value = mock_response
        
        client = LangChainChatClient(mock_model)
        
        messages = [{"role": "user", "content": "Test"}]
        response = await client.chat(messages)
        
        assert response["usage"]["prompt_tokens"] == 12
        assert response["usage"]["completion_tokens"] == 5
        assert response["usage"]["total_tokens"] == 17
    
    @pytest.mark.asyncio
    async def test_chat_no_usage_metadata(self):
        """测试没有 usage 元数据的情况"""
        mock_model = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = "Test response"
        mock_response.response_metadata = {}  # 没有 usage
        mock_model.ainvoke.return_value = mock_response
        
        client = LangChainChatClient(mock_model)
        
        messages = [{"role": "user", "content": "Test"}]
        response = await client.chat(messages)
        
        assert response["content"] == "Test response"
        assert response["usage"] == {}








