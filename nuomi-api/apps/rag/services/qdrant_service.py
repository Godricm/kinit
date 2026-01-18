#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : qdrant_service.py
# @IDE            : PyCharm
# @desc           : Qdrant 向量数据库服务

from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient, AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
import uuid


class QdrantService:
    """
    Qdrant 向量数据库服务
    """

    def __init__(self, host: str = "localhost", port: int = 6333):
        """
        初始化 Qdrant 客户端

        Args:
            host: Qdrant 服务器地址
            port: Qdrant 服务器端口
        """
        self.host = host
        self.port = port
        self.client = AsyncQdrantClient(host=host, port=port)

    async def create_collection(
        self,
        collection_name: str,
        vector_size: int,
        distance: str = "Cosine"
    ):
        """
        创建集合

        Args:
            collection_name: 集合名称
            vector_size: 向量维度
            distance: 距离度量（Cosine/Euclid/Dot）
        """
        distance_map = {
            "Cosine": Distance.COSINE,
            "Euclid": Distance.EUCLID,
            "Dot": Distance.DOT
        }

        try:
            await self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=distance_map.get(distance, Distance.COSINE)
                )
            )
        except Exception as e:
            # 如果集合已存在，忽略错误
            if "already exists" not in str(e).lower():
                raise

    async def delete_collection(self, collection_name: str):
        """
        删除集合

        Args:
            collection_name: 集合名称
        """
        await self.client.delete_collection(collection_name=collection_name)

    async def collection_exists(self, collection_name: str) -> bool:
        """
        检查集合是否存在

        Args:
            collection_name: 集合名称

        Returns:
            是否存在
        """
        try:
            collections = await self.client.get_collections()
            return any(col.name == collection_name for col in collections.collections)
        except Exception:
            return False

    async def upsert_vectors(
        self,
        collection_name: str,
        vectors: List[List[float]],
        payloads: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        插入或更新向量

        Args:
            collection_name: 集合名称
            vectors: 向量列表
            payloads: 元数据列表
            ids: ID 列表（可选，如果不提供则自动生成）

        Returns:
            插入的向量 ID 列表
        """
        if not ids:
            ids = [str(uuid.uuid4()) for _ in vectors]

        points = [
            PointStruct(
                id=point_id,
                vector=vector,
                payload=payload
            )
            for point_id, vector, payload in zip(ids, vectors, payloads)
        ]

        await self.client.upsert(
            collection_name=collection_name,
            points=points
        )

        return ids

    async def search(
        self,
        collection_name: str,
        query_vector: List[float],
        limit: int = 10,
        score_threshold: float = 0.0,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        向量检索

        Args:
            collection_name: 集合名称
            query_vector: 查询向量
            limit: 返回结果数量
            score_threshold: 最小相似度阈值
            filters: 过滤条件

        Returns:
            检索结果列表
        """
        # 构建过滤条件
        query_filter = None
        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(
                    FieldCondition(
                        key=key,
                        match=MatchValue(value=value)
                    )
                )
            if conditions:
                query_filter = Filter(must=conditions)

        # qdrant-client 1.16+ 使用 query_points 方法
        try:
            # 新版本 API
            from qdrant_client.models import QueryRequest
            results = await self.client.query_points(
                collection_name=collection_name,
                query=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=query_filter
            )
            results = results.points
        except (AttributeError, TypeError):
            # 旧版本 API 回退
            results = await self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=query_filter
            )

        # 格式化结果
        formatted_results = []
        for result in results:
            formatted_results.append({
                'id': result.id,
                'score': result.score,
                'payload': result.payload
            })

        return formatted_results

    async def delete_vectors(
        self,
        collection_name: str,
        ids: List[str]
    ):
        """
        删除向量

        Args:
            collection_name: 集合名称
            ids: 要删除的向量 ID 列表
        """
        await self.client.delete(
            collection_name=collection_name,
            points_selector=ids
        )

    async def delete_by_filter(
        self,
        collection_name: str,
        filters: Dict[str, Any]
    ):
        """
        按条件删除向量

        Args:
            collection_name: 集合名称
            filters: 过滤条件
        """
        conditions = []
        for key, value in filters.items():
            conditions.append(
                FieldCondition(
                    key=key,
                    match=MatchValue(value=value)
                )
            )

        if conditions:
            await self.client.delete(
                collection_name=collection_name,
                points_selector=Filter(must=conditions)
            )

    async def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """
        获取集合信息

        Args:
            collection_name: 集合名称

        Returns:
            集合信息
        """
        info = await self.client.get_collection(collection_name=collection_name)
        return {
            'name': collection_name,
            'vector_size': info.config.params.vectors.size,
            'distance': info.config.params.vectors.distance.value,
            'points_count': info.points_count
        }

    async def close(self):
        """关闭客户端连接"""
        await self.client.close()


# 单例模式
_qdrant_client: Optional[QdrantService] = None


def get_qdrant_client(host: str = "localhost", port: int = 6333) -> QdrantService:
    """
    获取 Qdrant 客户端单例

    Args:
        host: Qdrant 服务器地址
        port: Qdrant 服务器端口

    Returns:
        Qdrant 服务实例
    """
    global _qdrant_client
    if _qdrant_client is None:
        _qdrant_client = QdrantService(host=host, port=port)
    return _qdrant_client

