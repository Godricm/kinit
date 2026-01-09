#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : embedding_service.py
# @IDE            : PyCharm
# @desc           : 向量化服务

from typing import List
import httpx
from openai import AsyncOpenAI


class EmbeddingService:
    """
    向量化服务
    支持多种 Embedding 提供商
    """

    def __init__(self, provider: str = "openai", model: str = None, api_key: str = None, base_url: str = None):
        """
        初始化向量化服务

        Args:
            provider: 提供商（openai/anthropic/local）
            model: 模型名称
            api_key: API 密钥
            base_url: API 基础 URL
        """
        self.provider = provider.lower()
        self.model = model or self._get_default_model()
        self.api_key = api_key
        self.base_url = base_url

        if self.provider == "openai":
            self.client = AsyncOpenAI(
                api_key=api_key,
                base_url=base_url
            )

    def _get_default_model(self) -> str:
        """获取默认模型"""
        defaults = {
            "openai": "text-embedding-ada-002",
            "openai-3": "text-embedding-3-small",
            "anthropic": "voyage-large-2-instruct",
        }
        return defaults.get(self.provider, "text-embedding-ada-002")

    async def embed_text(self, text: str) -> List[float]:
        """
        将单个文本转换为向量

        Args:
            text: 文本内容

        Returns:
            向量（浮点数列表）
        """
        if self.provider == "openai":
            return await self._embed_openai([text])
        else:
            raise ValueError(f"不支持的提供商: {self.provider}")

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

        if self.provider == "openai":
            # 分批处理
            all_embeddings = []
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                embeddings = await self._embed_openai(batch)
                all_embeddings.extend(embeddings)
            return all_embeddings
        else:
            raise ValueError(f"不支持的提供商: {self.provider}")

    async def _embed_openai(self, texts: List[str]) -> List[List[float]]:
        """
        使用 OpenAI API 进行向量化

        Args:
            texts: 文本列表

        Returns:
            向量列表
        """
        try:
            response = await self.client.embeddings.create(
                model=self.model,
                input=texts
            )
            
            # 提取向量
            embeddings = [item.embedding for item in response.data]
            return embeddings
        
        except Exception as e:
            raise RuntimeError(f"OpenAI Embedding 失败: {str(e)}")

    async def get_embedding_dimension(self) -> int:
        """
        获取向量维度

        Returns:
            向量维度
        """
        # 测试一个简单的文本来获取维度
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

