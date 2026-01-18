#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : anthropic_client.py
# @IDE            : PyCharm
# @desc           : Anthropic 客户端

import json
import httpx
from typing import AsyncIterator, List, Dict, Any, Optional
from core.model_runtime.client import LLMClient, Message


class AnthropicClient(LLMClient):
    """Anthropic (Claude) 客户端"""
    
    def __init__(self, api_key: str, base_url: Optional[str] = None):
        """
        初始化 Anthropic 客户端
        
        :param api_key: API Key
        :param base_url: Base URL（默认使用官方地址）
        """
        if base_url is None:
            base_url = "https://api.anthropic.com/v1"
        super().__init__(api_key, base_url)
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
    
    def _format_messages(self, messages: List[Message]) -> List[Dict[str, str]]:
        """格式化消息列表（Anthropic 格式）"""
        # Anthropic 需要 system 消息单独处理
        system_messages = [msg.content for msg in messages if msg.role == "system"]
        other_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
            if msg.role != "system"
        ]
        
        result = {
            "messages": other_messages
        }
        if system_messages:
            result["system"] = "\n".join(system_messages)
        
        return result
    
    async def chat_completion(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """聊天补全"""
        url = f"{self.base_url}/messages"
        
        formatted = self._format_messages(messages)
        payload = {
            "model": model,
            "temperature": temperature,
            "stream": stream,
            **formatted
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        else:
            # Anthropic 需要 max_tokens
            payload["max_tokens"] = 4096
        
        # 合并其他参数
        payload.update({k: v for k, v in kwargs.items() if k not in payload})
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            if stream:
                async with client.stream(
                    "POST",
                    url,
                    headers=self._get_headers(),
                    json=payload
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str == "[DONE]":
                                break
                            try:
                                data = json.loads(data_str)
                                yield data
                            except json.JSONDecodeError:
                                continue
            else:
                response = await client.post(
                    url,
                    headers=self._get_headers(),
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                yield data
    
    async def completion(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """文本补全（使用 messages 接口实现）"""
        messages = [Message(role="user", content=prompt)]
        async for chunk in self.chat_completion(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            **kwargs
        ):
            yield chunk





