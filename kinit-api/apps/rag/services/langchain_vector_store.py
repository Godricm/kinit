#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : langchain_vector_store.py
# @IDE            : PyCharm
# @desc           : LangChain向量存储服务

from typing import List, Dict, Any, Optional, Tuple
from qdrant_client import QdrantClient, models
from langchain_qdrant import QdrantVectorStore
from langchain_core.embeddings import Embeddings
from langchain.docstore.document import Document

from .langchain_embedding import ConfigurableEmbeddingFactory


class LangChainVectorStoreService:
    """
    LangChain向量存储服务
    使用Qdrant作为向量数据库
    """
    
    def __init__(
        self,
        qdrant_url: str = "http://localhost:6333",
        qdrant_api_key: Optional[str] = None,
        prefer_grpc: bool = False
    ):
        """
        初始化向量存储服务
        
        Args:
            qdrant_url: Qdrant服务地址
            qdrant_api_key: Qdrant API密钥（可选）
            prefer_grpc: 是否优先使用gRPC协议
        """
        self.qdrant_client = QdrantClient(
            url=qdrant_url,
            api_key=qdrant_api_key,
            prefer_grpc=prefer_grpc
        )
        self._vector_stores: Dict[str, QdrantVectorStore] = {}
    
    def create_collection(
        self,
        collection_name: str,
        vector_size: int,
        distance: str = "Cosine",
        on_disk: bool = False,
        quantization_config: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> bool:
        """
        创建向量集合
        
        Args:
            collection_name: 集合名称
            vector_size: 向量维度
            distance: 距离度量（Cosine/Euclid/Dot）
            on_disk: 是否存储在磁盘上（节省内存）
            quantization_config: 量化配置（优化性能）
            
        Returns:
            bool: 是否创建成功
        """
        try:
            # 检查集合是否已存在
            collections = self.qdrant_client.get_collections()
            if any(col.name == collection_name for col in collections.collections):
                return True
            
            # 距离度量映射
            distance_map = {
                "Cosine": models.Distance.COSINE,
                "Euclid": models.Distance.EUCLID,
                "Dot": models.Distance.DOT,
            }
            
            vectors_config = models.VectorParams(
                size=vector_size,
                distance=distance_map.get(distance, models.Distance.COSINE),
                on_disk=on_disk
            )
            
            # 量化配置（可选，用于优化性能）
            quantization = None
            if quantization_config:
                if quantization_config.get('type') == 'scalar':
                    quantization = models.ScalarQuantization(
                        scalar=models.ScalarQuantizationConfig(
                            type=models.ScalarType.INT8,
                            quantile=quantization_config.get('quantile', 0.99),
                            always_ram=quantization_config.get('always_ram', False)
                        )
                    )
                elif quantization_config.get('type') == 'product':
                    quantization = models.ProductQuantization(
                        product=models.ProductQuantizationConfig(
                            compression=models.CompressionRatio.X16,
                            always_ram=quantization_config.get('always_ram', False)
                        )
                    )
            
            # 创建集合
            self.qdrant_client.create_collection(
                collection_name=collection_name,
                vectors_config=vectors_config,
                quantization_config=quantization,
                **kwargs
            )
            
            return True
        except Exception as e:
            print(f"创建集合失败: {str(e)}")
            return False
    
    def get_vector_store(
        self,
        collection_name: str,
        embeddings: Embeddings,
        **kwargs
    ) -> QdrantVectorStore:
        """
        获取向量存储实例
        
        Args:
            collection_name: 集合名称
            embeddings: Embedding实例
            
        Returns:
            QdrantVectorStore: LangChain Qdrant向量存储
        """
        cache_key = f"{collection_name}_{id(embeddings)}"
        
        if cache_key not in self._vector_stores:
            self._vector_stores[cache_key] = QdrantVectorStore(
                client=self.qdrant_client,
                collection_name=collection_name,
                embedding=embeddings,
                **kwargs
            )
        
        return self._vector_stores[cache_key]
    
    async def add_documents(
        self,
        collection_name: str,
        documents: List[Document],
        embeddings: Embeddings,
        batch_size: int = 100,
        parallel: int = 1,
        **kwargs
    ) -> List[str]:
        """
        批量添加文档到向量数据库
        
        Args:
            collection_name: 集合名称
            documents: 文档列表
            embeddings: Embedding实例
            batch_size: 批处理大小
            parallel: 并行数
            
        Returns:
            List[str]: 向量ID列表
        """
        vector_store = self.get_vector_store(collection_name, embeddings)
        
        # 分批处理
        all_ids = []
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            ids = await vector_store.aadd_documents(batch, **kwargs)
            all_ids.extend(ids)
        
        return all_ids
    
    async def similarity_search(
        self,
        collection_name: str,
        query: str,
        embeddings: Embeddings,
        k: int = 4,
        score_threshold: Optional[float] = None,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Document]:
        """
        相似度搜索
        
        Args:
            collection_name: 集合名称
            query: 查询文本
            embeddings: Embedding实例
            k: 返回结果数量
            score_threshold: 分数阈值（过滤低相关性结果）
            filter: 元数据过滤条件
            
        Returns:
            List[Document]: 相关文档列表
        """
        vector_store = self.get_vector_store(collection_name, embeddings)
        
        if score_threshold:
            # 使用分数阈值搜索
            return await vector_store.asimilarity_search_with_relevance_scores(
                query=query,
                k=k,
                score_threshold=score_threshold,
                filter=filter,
                **kwargs
            )
        else:
            # 普通相似度搜索
            return await vector_store.asimilarity_search(
                query=query,
                k=k,
                filter=filter,
                **kwargs
            )
    
    async def similarity_search_with_score(
        self,
        collection_name: str,
        query: str,
        embeddings: Embeddings,
        k: int = 4,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Tuple[Document, float]]:
        """
        相似度搜索（带分数）
        
        Returns:
            List[Tuple[Document, float]]: (文档, 相似度分数) 列表
        """
        vector_store = self.get_vector_store(collection_name, embeddings)
        
        return await vector_store.asimilarity_search_with_score(
            query=query,
            k=k,
            filter=filter,
            **kwargs
        )
    
    async def max_marginal_relevance_search(
        self,
        collection_name: str,
        query: str,
        embeddings: Embeddings,
        k: int = 4,
        fetch_k: int = 20,
        lambda_mult: float = 0.5,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Document]:
        """
        MMR搜索（最大边际相关性）
        在相似度和多样性之间平衡
        
        Args:
            k: 返回结果数量
            fetch_k: 初始检索数量
            lambda_mult: 多样性权重（0=最大多样性，1=最大相似度）
            
        Returns:
            List[Document]: 相关文档列表
        """
        vector_store = self.get_vector_store(collection_name, embeddings)
        
        return await vector_store.amax_marginal_relevance_search(
            query=query,
            k=k,
            fetch_k=fetch_k,
            lambda_mult=lambda_mult,
            filter=filter,
            **kwargs
        )
    
    def delete_documents(
        self,
        collection_name: str,
        ids: List[str]
    ) -> bool:
        """
        删除文档
        
        Args:
            collection_name: 集合名称
            ids: 向量ID列表
            
        Returns:
            bool: 是否删除成功
        """
        try:
            self.qdrant_client.delete(
                collection_name=collection_name,
                points_selector=models.PointIdsList(
                    points=ids
                )
            )
            return True
        except Exception as e:
            print(f"删除文档失败: {str(e)}")
            return False
    
    def delete_collection(
        self,
        collection_name: str
    ) -> bool:
        """
        删除集合
        
        Args:
            collection_name: 集合名称
            
        Returns:
            bool: 是否删除成功
        """
        try:
            self.qdrant_client.delete_collection(collection_name)
            # 清理缓存
            self._vector_stores = {
                k: v for k, v in self._vector_stores.items()
                if not k.startswith(f"{collection_name}_")
            }
            return True
        except Exception as e:
            print(f"删除集合失败: {str(e)}")
            return False
    
    def get_collection_info(
        self,
        collection_name: str
    ) -> Optional[Dict[str, Any]]:
        """
        获取集合信息
        
        Returns:
            Dict: 集合信息（向量数量、大小等）
        """
        try:
            info = self.qdrant_client.get_collection(collection_name)
            return {
                "name": collection_name,
                "vectors_count": info.vectors_count,
                "points_count": info.points_count,
                "indexed_vectors_count": info.indexed_vectors_count,
                "status": info.status,
                "optimizer_status": info.optimizer_status,
                "config": {
                    "vector_size": info.config.params.vectors.size,
                    "distance": info.config.params.vectors.distance.name
                }
            }
        except Exception as e:
            print(f"获取集合信息失败: {str(e)}")
            return None
    
    def create_payload_index(
        self,
        collection_name: str,
        field_name: str,
        field_type: str = "keyword"
    ) -> bool:
        """
        为元数据字段创建索引（优化过滤性能）
        
        Args:
            collection_name: 集合名称
            field_name: 字段名称
            field_type: 字段类型（keyword/integer/float/geo/text）
            
        Returns:
            bool: 是否创建成功
        """
        try:
            field_type_map = {
                "keyword": models.PayloadSchemaType.KEYWORD,
                "integer": models.PayloadSchemaType.INTEGER,
                "float": models.PayloadSchemaType.FLOAT,
                "geo": models.PayloadSchemaType.GEO,
                "text": models.PayloadSchemaType.TEXT,
            }
            
            self.qdrant_client.create_payload_index(
                collection_name=collection_name,
                field_name=field_name,
                field_schema=field_type_map.get(field_type, models.PayloadSchemaType.KEYWORD)
            )
            return True
        except Exception as e:
            print(f"创建索引失败: {str(e)}")
            return False


class VectorStoreManager:
    """向量存储管理器（单例）"""
    
    _instance = None
    _service: Optional[LangChainVectorStoreService] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def get_service(
        cls,
        qdrant_url: str = "http://localhost:6333",
        qdrant_api_key: Optional[str] = None
    ) -> LangChainVectorStoreService:
        """获取向量存储服务实例（单例）"""
        if cls._service is None:
            cls._service = LangChainVectorStoreService(
                qdrant_url=qdrant_url,
                qdrant_api_key=qdrant_api_key
            )
        return cls._service








