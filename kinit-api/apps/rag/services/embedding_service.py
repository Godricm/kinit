#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : embedding_service.py
# @IDE            : PyCharm
# @desc           : 向量化服务 - 统一入口，使用 EmbeddingClientFactory 支持多家提供商

from typing import List, Optional
from loguru import logger

from apps.rag.services.embedding_factory import EmbeddingClientFactory, EmbeddingClient


class EmbeddingService:
    """
    向量化服务
    使用 EmbeddingClientFactory 支持多家 LLM 提供商的 Embedding 模型
    """

    def __init__(
        self,
        provider: str = "openai",
        model: str = None,
        api_key: str = None,
        base_url: str = None
    ):
        """
        初始化向量化服务

        Args:
            provider: 提供商（openai/ollama/qwen/glm/moonshot/yi/deepseek/mistral/voyage）
            model: 模型名称
            api_key: API 密钥
            base_url: API 基础 URL
        """
        self.provider = provider.lower() if provider else "openai"
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        
        # 使用工厂创建客户端
        self.client: EmbeddingClient = EmbeddingClientFactory.create_client(
            provider_type=self.provider,
            api_key=api_key,
            base_url=base_url,
            model=model
        )
        
        logger.info(f"EmbeddingService 初始化完成: provider={self.provider}, model={model}")

    async def embed_text(self, text: str) -> List[float]:
        """
        将单个文本转换为向量

        Args:
            text: 文本内容

        Returns:
            向量（浮点数列表）
        """
        return await self.client.embed_text(text)

    async def embed_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        """
        批量将文本转换为向量

        Args:
            texts: 文本列表
            batch_size: 批次大小

        Returns:
            向量列表
        """
        if not texts:
            return []
        
        return await self.client.embed_batch(texts, batch_size)

    async def get_embedding_dimension(self) -> int:
        """
        获取向量维度

        Returns:
            向量维度
        """
        test_embedding = await self.embed_text("test")
        return len(test_embedding)

    @staticmethod
    def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """
        计算余弦相似度

        Args:
            vec1: 向量1
            vec2: 向量2

        Returns:
            相似度分数（0-1）
        """
        import numpy as np
        
        vec1_np = np.array(vec1)
        vec2_np = np.array(vec2)
        
        dot_product = np.dot(vec1_np, vec2_np)
        norm1 = np.linalg.norm(vec1_np)
        norm2 = np.linalg.norm(vec2_np)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
