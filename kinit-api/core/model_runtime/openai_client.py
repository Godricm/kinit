#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : openai_client.py
# @IDE            : PyCharm
# @desc           : OpenAI 客户端

import json
import httpx
from typing import AsyncIterator, List, Dict, Any, Optional
from core.model_runtime.client import LLMClient, Message


class OpenAIClient(LLMClient):
    """OpenAI 客户端"""
    
    def __init__(self, api_key: str, base_url: Optional[str] = None, organization_id: Optional[str] = None):
        """
        初始化 OpenAI 客户端
        
        :param api_key: API Key
        :param base_url: Base URL（默认使用官方地址）
        :param organization_id: Organization ID（可选）
        """
        if base_url is None:
            base_url = "https://api.openai.com/v1"
        super().__init__(api_key, base_url, organization_id=organization_id)
        self.organization_id = organization_id
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        if self.organization_id:
            headers["OpenAI-Organization"] = self.organization_id
        return headers
    
    def _format_messages(self, messages: List[Message]) -> List[Dict[str, str]]:
        """格式化消息列表"""
        return [{"role": msg.role, "content": msg.content} for msg in messages]
    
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
        url = f"{self.base_url}/chat/completions"
        
        payload = {
            "model": model,
            "messages": self._format_messages(messages),
            "temperature": temperature,
            "stream": stream
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        
        # 合并其他参数
        payload.update(kwargs)
        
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
        """文本补全（使用 chat 接口实现）"""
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





