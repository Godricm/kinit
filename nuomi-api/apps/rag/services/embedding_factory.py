#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : embedding_factory.py
# @IDE            : PyCharm
# @desc           : Embedding 客户端工厂 - 支持多家 LLM 提供商的 Embedding 模型

from typing import List, Optional, Dict, Any
from abc import ABC, abstractmethod
import httpx
from loguru import logger


class EmbeddingClient(ABC):
    """Embedding 客户端抽象基类"""
    
    @abstractmethod
    async def embed_text(self, text: str) -> List[float]:
        """将单个文本转换为向量"""
        pass
    
    @abstractmethod
    async def embed_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        """批量将文本转换为向量"""
        pass


class OpenAIEmbeddingClient(EmbeddingClient):
    """OpenAI 兼容的 Embedding 客户端（支持 OpenAI、Qwen、GLM、Moonshot、Yi、DeepSeek、Mistral）"""
    
    def __init__(self, api_key: str, base_url: str = None, model: str = "text-embedding-ada-002"):
        from openai import AsyncOpenAI
        self.model = model
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url
        )
    
    async def embed_text(self, text: str) -> List[float]:
        embeddings = await self.embed_batch([text])
        return embeddings[0] if embeddings else []
    
    async def embed_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        if not texts:
            return []
        
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            response = await self.client.embeddings.create(
                model=self.model,
                input=batch
            )
            embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(embeddings)
        
        return all_embeddings


class OllamaEmbeddingClient(EmbeddingClient):
    """Ollama Embedding 客户端"""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "nomic-embed-text"):
        self.base_url = base_url.rstrip("/")
        self.model = model
        logger.info(f"初始化 Ollama Embedding 客户端: {self.base_url}, model={self.model}")
    
    async def embed_text(self, text: str) -> List[float]:
        url = f"{self.base_url}/api/embeddings"
        payload = {
            "model": self.model,
            "prompt": text
        }
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            
            embedding = data.get("embedding", [])
            if not embedding:
                raise RuntimeError("Ollama 返回空向量")
            
            return embedding
    
    async def embed_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        if not texts:
            return []
        
        # Ollama 不支持批量，逐个处理
        all_embeddings = []
        for text in texts:
            embedding = await self.embed_text(text)
            all_embeddings.append(embedding)
        
        return all_embeddings


class VoyageEmbeddingClient(EmbeddingClient):
    """Voyage AI Embedding 客户端（Anthropic 推荐的 Embedding 服务）"""
    
    def __init__(self, api_key: str, model: str = "voyage-2"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.voyageai.com/v1"
    
    async def embed_text(self, text: str) -> List[float]:
        embeddings = await self.embed_batch([text])
        return embeddings[0] if embeddings else []
    
    async def embed_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        if not texts:
            return []
        
        url = f"{self.base_url}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            payload = {
                "model": self.model,
                "input": batch
            }
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                
                embeddings = [item["embedding"] for item in data.get("data", [])]
                all_embeddings.extend(embeddings)
        
        return all_embeddings


class EmbeddingClientFactory:
    """Embedding 客户端工厂类"""
    
    # 支持 OpenAI 兼容 Embedding API 的提供商
    OPENAI_COMPATIBLE_PROVIDERS = {
        "openai", "qwen", "glm", "moonshot", "yi", "deepseek", "mistral"
    }
    
    # 各提供商的默认 Embedding Base URL
    DEFAULT_BASE_URLS = {
        "openai": "https://api.openai.com/v1",
        "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "glm": "https://open.bigmodel.cn/api/paas/v4",
        "moonshot": "https://api.moonshot.cn/v1",
        "yi": "https://api.lingyiwanwu.com/v1",
        "deepseek": "https://api.deepseek.com/v1",
        "mistral": "https://api.mistral.ai/v1",
        "ollama": "http://localhost:11434",
        "voyage": "https://api.voyageai.com/v1",
    }
    
    # 各提供商的默认 Embedding 模型
    DEFAULT_MODELS = {
        "openai": "text-embedding-3-small",
        "qwen": "text-embedding-v3",
        "glm": "embedding-3",
        "moonshot": "moonshot-v1-embedding",
        "yi": "yi-embedding",
        "deepseek": "deepseek-embedding",
        "mistral": "mistral-embed",
        "ollama": "nomic-embed-text",
        "voyage": "voyage-2",
        "anthropic": "voyage-2",  # Anthropic 推荐使用 Voyage
    }
    
    @classmethod
    def create_client(
        cls,
        provider_type: str,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        **kwargs
    ) -> EmbeddingClient:
        """
        创建 Embedding 客户端
        
        :param provider_type: 提供商类型
        :param api_key: API Key
        :param base_url: Base URL（可选，使用默认值）
        :param model: 模型名称（可选，使用默认值）
        :param kwargs: 其他配置参数
        :return: Embedding 客户端实例
        :raises ValueError: 不支持的提供商类型
        """
        provider_type = provider_type.strip().lower() if provider_type else "openai"
        
        # 使用默认值
        if base_url is None:
            base_url = cls.DEFAULT_BASE_URLS.get(provider_type)
        if model is None:
            model = cls.DEFAULT_MODELS.get(provider_type, "text-embedding-3-small")
        
        logger.info(f"创建 Embedding 客户端: provider={provider_type}, model={model}, base_url={base_url}")
        
        # OpenAI 兼容的提供商
        if provider_type in cls.OPENAI_COMPATIBLE_PROVIDERS:
            if not api_key:
                raise ValueError(f"{provider_type} 提供商需要 API Key")
            return OpenAIEmbeddingClient(
                api_key=api_key,
                base_url=base_url,
                model=model
            )
        
        # Ollama（本地部署，不需要 API Key）
        elif provider_type == "ollama":
            return OllamaEmbeddingClient(
                base_url=base_url or "http://localhost:11434",
                model=model
            )
        
        # Voyage AI（Anthropic 推荐）
        elif provider_type in ("voyage", "anthropic"):
            if not api_key:
                raise ValueError("Voyage AI 需要 API Key")
            return VoyageEmbeddingClient(
                api_key=api_key,
                model=model
            )
        
        else:
            raise ValueError(f"不支持的 Embedding 提供商: {provider_type}")
    
    @classmethod
    def get_all_providers(cls) -> Dict[str, Dict[str, Any]]:
        """获取所有支持的 Embedding 提供商信息"""
        return {
            "openai": {
                "name": "OpenAI",
                "models": ["text-embedding-3-small", "text-embedding-3-large", "text-embedding-ada-002"],
                "requires_api_key": True,
            },
            "qwen": {
                "name": "阿里云通义千问",
                "models": ["text-embedding-v3", "text-embedding-v2"],
                "requires_api_key": True,
            },
            "glm": {
                "name": "智谱AI",
                "models": ["embedding-3", "embedding-2"],
                "requires_api_key": True,
            },
            "ollama": {
                "name": "Ollama (本地)",
                "models": ["nomic-embed-text", "mxbai-embed-large", "bge-m3", "bge-large-zh"],
                "requires_api_key": False,
            },
            "voyage": {
                "name": "Voyage AI",
                "models": ["voyage-2", "voyage-large-2", "voyage-code-2"],
                "requires_api_key": True,
            },
        }

