"""
LangChain 统一聊天客户端

提供统一的聊天接口，支持 JSON 模式和 SSE 流式模式
"""

from typing import Any, AsyncIterator
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.language_models import BaseChatModel


class LangChainChatClient:
    """统一的聊天客户端"""
    
    def __init__(self, chat_model: BaseChatModel):
        """
        初始化聊天客户端
        
        Args:
            chat_model: LangChain ChatModel 实例
        """
        self.chat_model = chat_model
    
    async def chat(
        self,
        messages: list[dict[str, str]],
        system_prompt: str | None = None
    ) -> dict[str, Any]:
        """
        非流式聊天（JSON 模式）
        
        Args:
            messages: 消息列表，格式: [{"role": "user", "content": "..."}]
            system_prompt: 系统提示词
            
        Returns:
            响应字典，包含 content, role, usage 等字段
        """
        # 转换消息格式
        langchain_messages = self._convert_messages(messages, system_prompt)
        
        # 调用 LangChain
        response = await self.chat_model.ainvoke(langchain_messages)
        
        # 提取 token 使用量
        usage = {}
        if hasattr(response, "response_metadata"):
            metadata = response.response_metadata
            if "token_usage" in metadata:
                token_usage = metadata["token_usage"]
                usage = {
                    "prompt_tokens": token_usage.get("prompt_tokens", 0),
                    "completion_tokens": token_usage.get("completion_tokens", 0),
                    "total_tokens": token_usage.get("total_tokens", 0),
                }
            elif "usage" in metadata:
                # Anthropic 格式
                anthropic_usage = metadata["usage"]
                usage = {
                    "prompt_tokens": anthropic_usage.get("input_tokens", 0),
                    "completion_tokens": anthropic_usage.get("output_tokens", 0),
                    "total_tokens": (
                        anthropic_usage.get("input_tokens", 0) + 
                        anthropic_usage.get("output_tokens", 0)
                    ),
                }
        
        return {
            "content": response.content,
            "role": "assistant",
            "usage": usage,
        }
    
    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        system_prompt: str | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        """
        流式聊天（SSE 模式）
        
        Args:
            messages: 消息列表，格式: [{"role": "user", "content": "..."}]
            system_prompt: 系统提示词
            
        Yields:
            响应块字典，包含 content, role 等字段
        """
        # 转换消息格式
        langchain_messages = self._convert_messages(messages, system_prompt)
        
        # 流式调用 LangChain
        async for chunk in self.chat_model.astream(langchain_messages):
            # 只输出有内容的块
            if chunk.content:
                yield {
                    "content": chunk.content,
                    "role": "assistant",
                }
    
    def _convert_messages(
        self,
        messages: list[dict[str, str]],
        system_prompt: str | None = None
    ) -> list[HumanMessage | SystemMessage | AIMessage]:
        """
        转换消息格式为 LangChain 格式
        
        Args:
            messages: 原始消息列表
            system_prompt: 系统提示词
            
        Returns:
            LangChain 消息列表
        """
        langchain_messages: list[HumanMessage | SystemMessage | AIMessage] = []
        
        # 添加系统提示词
        if system_prompt:
            langchain_messages.append(SystemMessage(content=system_prompt))
        
        # 转换历史消息
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "user":
                langchain_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                langchain_messages.append(AIMessage(content=content))
            # system 角色已在开头添加，这里忽略
        
        return langchain_messages








