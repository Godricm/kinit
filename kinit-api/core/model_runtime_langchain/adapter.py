"""
LangChain 适配器 - 让 LangChain 兼容现有的 LLMClient 接口

这个适配器允许逐步迁移到 LangChain，同时保持向后兼容
"""

from typing import AsyncIterator, Dict, Any
from core.model_runtime import LLMClient, Message as LLMMessage
from core.model_runtime_langchain import LangChainClientFactory, LangChainChatClient


class LangChainAdapter(LLMClient):
    """
    LangChain 适配器：将 LangChain 客户端适配为现有的 LLMClient 接口
    
    这样可以在不修改 chat_service.py 的情况下使用 LangChain
    """
    
    def __init__(self, provider_type: str, **config):
        """
        初始化 LangChain 适配器
        
        Args:
            provider_type: 提供商类型
            **config: 配置参数（api_key, base_url 等）
        """
        self.provider_type = provider_type
        self.config = config
        
        # 创建 LangChain 客户端（延迟初始化，在第一次调用时创建）
        self._langchain_client = None
    
    def _ensure_client(self, model: str, temperature: float):
        """确保 LangChain 客户端已创建"""
        if self._langchain_client is None:
            chat_model = LangChainClientFactory.create_chat_model(
                provider_type=self.provider_type,
                model_name=model,
                temperature=temperature,
                api_key=self.config.get("api_key"),
                api_base=self.config.get("base_url"),
            )
            self._langchain_client = LangChainChatClient(chat_model)
    
    async def chat_completion(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = None,
        stream: bool = False,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        兼容原有的 chat_completion 接口
        
        将 LangChain 的响应格式转换为原有格式
        """
        self._ensure_client(model, temperature)
        
        # 转换消息格式：LLMMessage -> dict
        converted_messages = []
        system_prompt = None
        
        for msg in messages:
            if msg.role == "system":
                system_prompt = msg.content
            else:
                converted_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
        
        if stream:
            # 流式模式
            async for chunk in self._langchain_client.chat_stream(
                messages=converted_messages,
                system_prompt=system_prompt
            ):
                # 转换为 OpenAI 兼容格式
                yield {
                    "choices": [{
                        "delta": {
                            "content": chunk.get("content", ""),
                            "role": "assistant"
                        },
                        "finish_reason": None
                    }]
                }
            
            # 发送结束标记
            yield {
                "choices": [{
                    "delta": {},
                    "finish_reason": "stop"
                }]
            }
        else:
            # 非流式模式
            response = await self._langchain_client.chat(
                messages=converted_messages,
                system_prompt=system_prompt
            )
            
            # 转换为 OpenAI 兼容格式
            yield {
                "choices": [{
                    "message": {
                        "content": response["content"],
                        "role": "assistant"
                    },
                    "finish_reason": "stop"
                }],
                "usage": response.get("usage", {})
            }








