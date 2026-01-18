#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : langchain_retriever.py
# @IDE            : PyCharm
# @desc           : LangChain高级检索器服务

from typing import List, Dict, Any, Optional
from enum import Enum

from langchain.retrievers import (
    ContextualCompressionRetriever,
    EnsembleRetriever,
    MultiQueryRetriever,
    ParentDocumentRetriever,
)
from langchain.retrievers.document_compressors import (
    DocumentCompressorPipeline,
    EmbeddingsFilter,
)
from langchain_community.document_transformers import (
    EmbeddingsRedundantFilter,
)
from langchain_core.retrievers import BaseRetriever
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseLanguageModel
from langchain.storage import InMemoryStore
from langchain_community.retrievers import BM25Retriever
from langchain_qdrant import QdrantVectorStore


class RetrieverStrategy(str, Enum):
    """检索策略枚举"""
    VECTOR = "vector"  # 向量检索
    BM25 = "bm25"  # 关键词检索（BM25）
    HYBRID = "hybrid"  # 混合检索（向量+BM25）
    MULTI_QUERY = "multi_query"  # 多查询检索
    PARENT_DOCUMENT = "parent_document"  # 父文档检索
    CONTEXTUAL_COMPRESSION = "contextual_compression"  # 上下文压缩检索


class RetrievalConfig:
    """检索配置"""
    
    # 预设配置
    PRESETS = {
        "fast": {
            "strategy": RetrieverStrategy.VECTOR,
            "search_kwargs": {"k": 4},
            "description": "快速检索，适合实时场景"
        },
        "balanced": {
            "strategy": RetrieverStrategy.HYBRID,
            "search_kwargs": {"k": 6},
            "weights": [0.5, 0.5],
            "description": "平衡检索，推荐大多数场景"
        },
        "high_quality": {
            "strategy": RetrieverStrategy.CONTEXTUAL_COMPRESSION,
            "search_kwargs": {"k": 10},
            "compression_threshold": 0.7,
            "description": "高质量检索，过滤冗余信息"
        },
        "comprehensive": {
            "strategy": RetrieverStrategy.MULTI_QUERY,
            "search_kwargs": {"k": 8},
            "num_queries": 3,
            "description": "全面检索，生成多个查询角度"
        }
    }


class AdvancedRetrieverFactory:
    """
    高级检索器工厂
    支持多种检索策略和优化技术
    """
    
    @classmethod
    def create_retriever(
        cls,
        strategy: RetrieverStrategy,
        vector_store: QdrantVectorStore,
        embeddings: Embeddings,
        llm: Optional[BaseLanguageModel] = None,
        documents: Optional[List[Any]] = None,
        **kwargs
    ) -> BaseRetriever:
        """
        创建检索器
        
        Args:
            strategy: 检索策略
            vector_store: 向量存储
            embeddings: Embedding实例
            llm: 语言模型（某些策略需要）
            documents: 文档列表（某些策略需要）
            **kwargs: 其他配置参数
            
        Returns:
            BaseRetriever: LangChain检索器实例
        """
        
        if strategy == RetrieverStrategy.VECTOR:
            return cls._create_vector_retriever(vector_store, **kwargs)
        
        elif strategy == RetrieverStrategy.BM25:
            return cls._create_bm25_retriever(documents, **kwargs)
        
        elif strategy == RetrieverStrategy.HYBRID:
            return cls._create_hybrid_retriever(
                vector_store, documents, embeddings, **kwargs
            )
        
        elif strategy == RetrieverStrategy.MULTI_QUERY:
            return cls._create_multi_query_retriever(
                vector_store, llm, **kwargs
            )
        
        elif strategy == RetrieverStrategy.PARENT_DOCUMENT:
            return cls._create_parent_document_retriever(
                vector_store, documents, **kwargs
            )
        
        elif strategy == RetrieverStrategy.CONTEXTUAL_COMPRESSION:
            return cls._create_contextual_compression_retriever(
                vector_store, embeddings, llm, **kwargs
            )
        
        else:
            raise ValueError(f"不支持的检索策略: {strategy}")
    
    @classmethod
    def _create_vector_retriever(
        cls,
        vector_store: QdrantVectorStore,
        search_type: str = "similarity",
        search_kwargs: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> BaseRetriever:
        """
        创建向量检索器
        
        Args:
            search_type: 搜索类型（similarity/mmr/similarity_score_threshold）
            search_kwargs: 搜索参数
                - k: 返回结果数量
                - score_threshold: 相似度阈值
                - fetch_k: MMR初始检索数量
                - lambda_mult: MMR多样性权重
        """
        default_search_kwargs = {"k": 4}
        if search_kwargs:
            default_search_kwargs.update(search_kwargs)
        
        return vector_store.as_retriever(
            search_type=search_type,
            search_kwargs=default_search_kwargs
        )
    
    @classmethod
    def _create_bm25_retriever(
        cls,
        documents: List[Any],
        k: int = 4,
        **kwargs
    ) -> BM25Retriever:
        """
        创建BM25关键词检索器
        
        Args:
            documents: 文档列表
            k: 返回结果数量
        """
        if not documents:
            raise ValueError("BM25检索器需要提供文档列表")
        
        return BM25Retriever.from_documents(
            documents=documents,
            k=k
        )
    
    @classmethod
    def _create_hybrid_retriever(
        cls,
        vector_store: QdrantVectorStore,
        documents: List[Any],
        embeddings: Embeddings,
        weights: Optional[List[float]] = None,
        search_kwargs: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> EnsembleRetriever:
        """
        创建混合检索器（向量 + BM25）
        使用RRF（Reciprocal Rank Fusion）融合结果
        
        Args:
            weights: 权重列表 [向量权重, BM25权重]，默认 [0.5, 0.5]
            search_kwargs: 搜索参数
        """
        if not documents:
            raise ValueError("混合检索器需要提供文档列表")
        
        # 默认权重
        if weights is None:
            weights = [0.5, 0.5]
        
        # 创建向量检索器
        vector_retriever = cls._create_vector_retriever(
            vector_store,
            search_kwargs=search_kwargs
        )
        
        # 创建BM25检索器
        bm25_retriever = cls._create_bm25_retriever(
            documents,
            k=search_kwargs.get('k', 4) if search_kwargs else 4
        )
        
        # 组合检索器
        return EnsembleRetriever(
            retrievers=[vector_retriever, bm25_retriever],
            weights=weights
        )
    
    @classmethod
    def _create_multi_query_retriever(
        cls,
        vector_store: QdrantVectorStore,
        llm: BaseLanguageModel,
        num_queries: int = 3,
        search_kwargs: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> MultiQueryRetriever:
        """
        创建多查询检索器
        使用LLM生成多个查询视角，提高召回率
        
        Args:
            llm: 语言模型
            num_queries: 生成查询数量
            search_kwargs: 搜索参数
        """
        if not llm:
            raise ValueError("多查询检索器需要提供LLM")
        
        base_retriever = cls._create_vector_retriever(
            vector_store,
            search_kwargs=search_kwargs
        )
        
        return MultiQueryRetriever.from_llm(
            retriever=base_retriever,
            llm=llm,
            include_original=True
        )
    
    @classmethod
    def _create_parent_document_retriever(
        cls,
        vector_store: QdrantVectorStore,
        documents: List[Any],
        child_splitter = None,
        parent_splitter = None,
        **kwargs
    ) -> ParentDocumentRetriever:
        """
        创建父文档检索器
        检索小块（child），返回大块（parent）
        
        Args:
            child_splitter: 子文档分割器
            parent_splitter: 父文档分割器（可选）
        """
        if not documents:
            raise ValueError("父文档检索器需要提供文档列表")
        
        # 父文档存储（内存）
        docstore = InMemoryStore()
        
        retriever = ParentDocumentRetriever(
            vectorstore=vector_store,
            docstore=docstore,
            child_splitter=child_splitter,
            parent_splitter=parent_splitter
        )
        
        # 添加文档
        retriever.add_documents(documents)
        
        return retriever
    
    @classmethod
    def _create_contextual_compression_retriever(
        cls,
        vector_store: QdrantVectorStore,
        embeddings: Embeddings,
        llm: Optional[BaseLanguageModel] = None,
        compression_threshold: float = 0.7,
        redundant_threshold: float = 0.95,
        search_kwargs: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> ContextualCompressionRetriever:
        """
        创建上下文压缩检索器
        过滤冗余信息，提高结果质量
        
        Args:
            embeddings: Embedding实例
            llm: 语言模型（可选，用于重排序）
            compression_threshold: 压缩阈值
            redundant_threshold: 冗余过滤阈值
            search_kwargs: 搜索参数
        """
        base_retriever = cls._create_vector_retriever(
            vector_store,
            search_kwargs=search_kwargs or {"k": 10}  # 初始检索更多
        )
        
        # 构建压缩器管道
        compressors = []
        
        # 1. 冗余过滤器
        redundant_filter = EmbeddingsRedundantFilter(
            embeddings=embeddings,
            similarity_threshold=redundant_threshold
        )
        compressors.append(redundant_filter)
        
        # 2. 相似度过滤器
        embeddings_filter = EmbeddingsFilter(
            embeddings=embeddings,
            similarity_threshold=compression_threshold
        )
        compressors.append(embeddings_filter)
        
        # 组合压缩器
        pipeline_compressor = DocumentCompressorPipeline(
            transformers=compressors
        )
        
        return ContextualCompressionRetriever(
            base_compressor=pipeline_compressor,
            base_retriever=base_retriever
        )
    
    @classmethod
    def create_reranker_retriever(
        cls,
        base_retriever: BaseRetriever,
        reranker_type: str = "cohere",
        api_key: Optional[str] = None,
        top_n: int = 4,
        **kwargs
    ) -> BaseRetriever:
        """
        创建重排序检索器（可选功能）
        使用专门的重排序模型提高结果质量
        
        Args:
            base_retriever: 基础检索器
            reranker_type: 重排序器类型（cohere/cross-encoder）
            api_key: API密钥（Cohere需要）
            top_n: 返回top-N结果
        """
        try:
            if reranker_type == "cohere":
                from langchain.retrievers.document_compressors import CohereRerank
                
                compressor = CohereRerank(
                    cohere_api_key=api_key,
                    top_n=top_n
                )
            
            elif reranker_type == "cross-encoder":
                from langchain_community.cross_encoders import HuggingFaceCrossEncoder
                from langchain.retrievers.document_compressors import CrossEncoderReranker
                
                model = HuggingFaceCrossEncoder(
                    model_name=kwargs.get("model_name", "cross-encoder/ms-marco-MiniLM-L-6-v2")
                )
                compressor = CrossEncoderReranker(
                    model=model,
                    top_n=top_n
                )
            
            else:
                raise ValueError(f"不支持的重排序器类型: {reranker_type}")
            
            return ContextualCompressionRetriever(
                base_compressor=compressor,
                base_retriever=base_retriever
            )
        
        except ImportError as e:
            print(f"重排序器依赖未安装: {str(e)}")
            return base_retriever


class RetrieverManager:
    """检索器管理器"""
    
    def __init__(
        self,
        vector_store: QdrantVectorStore,
        embeddings: Embeddings,
        llm: Optional[BaseLanguageModel] = None,
        documents: Optional[List[Any]] = None
    ):
        """
        初始化检索器管理器
        
        Args:
            vector_store: 向量存储
            embeddings: Embedding实例
            llm: 语言模型（可选）
            documents: 文档列表（可选）
        """
        self.vector_store = vector_store
        self.embeddings = embeddings
        self.llm = llm
        self.documents = documents
        self._retrievers: Dict[str, BaseRetriever] = {}
    
    def get_retriever(
        self,
        strategy: RetrieverStrategy = RetrieverStrategy.VECTOR,
        cache_key: Optional[str] = None,
        **kwargs
    ) -> BaseRetriever:
        """
        获取检索器（支持缓存）
        
        Args:
            strategy: 检索策略
            cache_key: 缓存键（可选）
            **kwargs: 策略参数
            
        Returns:
            BaseRetriever: 检索器实例
        """
        # 生成缓存键
        if cache_key is None:
            cache_key = f"{strategy.value}_{hash(frozenset(kwargs.items()))}"
        
        # 检查缓存
        if cache_key in self._retrievers:
            return self._retrievers[cache_key]
        
        # 创建检索器
        retriever = AdvancedRetrieverFactory.create_retriever(
            strategy=strategy,
            vector_store=self.vector_store,
            embeddings=self.embeddings,
            llm=self.llm,
            documents=self.documents,
            **kwargs
        )
        
        # 缓存
        self._retrievers[cache_key] = retriever
        
        return retriever
    
    def clear_cache(self):
        """清理缓存"""
        self._retrievers.clear()








