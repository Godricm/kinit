#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : rag_service.py
# @IDE            : PyCharm
# @desc           : RAG集成服务（整合所有RAG功能）

from typing import List, Dict, Any, Optional, AsyncIterator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from apps.rag.models import Dataset, DocumentChunk
from apps.rag.services.langchain_embedding import ConfigurableEmbeddingFactory
from apps.rag.services.langchain_chunking import (
    AdvancedChunkingFactory,
    AdvancedChunkConfig,
    ChunkStrategy
)
from apps.rag.services.langchain_vector_store import VectorStoreManager
from apps.rag.services.langchain_retriever import (
    AdvancedRetrieverFactory,
    RetrieverStrategy,
    RetrieverManager
)
from apps.rag.services.langchain_rag_chain import RAGChainFactory, RAGMode
from core.model_runtime_langchain.factory import LangChainClientFactory
from langchain.docstore.document import Document


class RAGIntegrationService:
    """
    RAG集成服务
    提供完整的RAG功能：文档处理、检索、对话
    """
    
    def __init__(
        self,
        db: AsyncSession,
        qdrant_url: str = "http://localhost:6333",
        qdrant_api_key: Optional[str] = None
    ):
        """
        初始化RAG服务
        
        Args:
            db: 数据库会话
            qdrant_url: Qdrant服务地址
            qdrant_api_key: Qdrant API密钥
        """
        self.db = db
        self.vector_store_service = VectorStoreManager.get_service(
            qdrant_url=qdrant_url,
            qdrant_api_key=qdrant_api_key
        )
    
    async def get_dataset_config(self, dataset_id: int) -> Dict[str, Any]:
        """
        获取知识库配置
        
        Returns:
            {
                "embedding_config": dict,
                "chunk_config": dict,
                "retrieval_config": dict
            }
        """
        result = await self.db.execute(
            select(Dataset).where(Dataset.id == dataset_id)
        )
        dataset = result.scalar_one_or_none()
        
        if not dataset:
            raise ValueError(f"知识库不存在: {dataset_id}")
        
        return {
            "embedding_config": dataset.embedding_config or self._get_default_embedding_config(),
            "chunk_config": dataset.chunk_config or self._get_default_chunk_config(),
            "retrieval_config": dataset.retrieval_config or self._get_default_retrieval_config()
        }
    
    @staticmethod
    def _get_default_embedding_config() -> Dict[str, Any]:
        """默认Embedding配置"""
        return {
            "provider": "openai",
            "model": "text-embedding-3-small",
            "dimension": 1536,
            "batch_size": 100,
            "normalize": True
        }
    
    @staticmethod
    def _get_default_chunk_config() -> Dict[str, Any]:
        """默认分块配置"""
        return {
            "strategy": "recursive",
            "chunk_size": 1000,
            "chunk_overlap": 200,
            "separators": ["\n\n", "\n", "。", "！", "？", ".", " ", ""],
            "filter_empty_chunks": True,
            "filter_duplicates": True,
            "min_quality_score": 0.5
        }
    
    @staticmethod
    def _get_default_retrieval_config() -> Dict[str, Any]:
        """默认检索配置"""
        return {
            "strategy": "hybrid",
            "search_kwargs": {"k": 6},
            "weights": [0.5, 0.5],
            "score_threshold": 0.7
        }
    
    async def process_document(
        self,
        dataset_id: int,
        document_id: int,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        处理文档：分块 + 向量化 + 存储
        
        Args:
            dataset_id: 知识库ID
            document_id: 文档ID
            content: 文档内容
            metadata: 文档元数据
            
        Returns:
            {
                "chunk_count": int,
                "vector_ids": List[str],
                "quality_metrics": dict
            }
        """
        try:
            # 获取配置
            config = await self.get_dataset_config(dataset_id)
            embedding_config = config["embedding_config"]
            chunk_config = config["chunk_config"]
            
            # 1. 创建Embedding实例
            embeddings = ConfigurableEmbeddingFactory.create_embeddings(
                provider=embedding_config["provider"],
                model=embedding_config["model"],
                api_key=embedding_config.get("api_key"),
                api_base=embedding_config.get("api_base"),
                dimension=embedding_config.get("dimension"),
                normalize=embedding_config.get("normalize", True)
            )
            
            # 2. 文档分块
            doc = Document(page_content=content, metadata=metadata or {})
            chunk_strategy = ChunkStrategy(chunk_config["strategy"])
            
            advanced_config = AdvancedChunkConfig(
                strategy=chunk_strategy,
                chunk_size=chunk_config.get("chunk_size", 1000),
                chunk_overlap=chunk_config.get("chunk_overlap", 200),
                separators=chunk_config.get("separators"),
                filter_empty_chunks=chunk_config.get("filter_empty_chunks", True),
                filter_duplicates=chunk_config.get("filter_duplicates", True),
                min_quality_score=chunk_config.get("min_quality_score", 0.5),
                embeddings=embeddings if chunk_strategy == ChunkStrategy.SEMANTIC else None
            )
            
            chunks, quality_metrics = AdvancedChunkingFactory.split_documents(
                [doc],
                advanced_config
            )
            
            # 3. 创建向量集合（如果不存在）
            collection_name = f"dataset_{dataset_id}"
            self.vector_store_service.create_collection(
                collection_name=collection_name,
                vector_size=embedding_config.get("dimension", 1536),
                distance="Cosine"
            )
            
            # 4. 存储向量
            vector_ids = await self.vector_store_service.add_documents(
                collection_name=collection_name,
                documents=chunks,
                embeddings=embeddings,
                batch_size=embedding_config.get("batch_size", 100)
            )
            
            # 5. 存储分块元数据到MySQL
            for idx, (chunk, vector_id) in enumerate(zip(chunks, vector_ids)):
                db_chunk = DocumentChunk(
                    document_id=document_id,
                    dataset_id=dataset_id,
                    content=chunk.page_content,
                    word_count=len(chunk.page_content),
                    position=idx,
                    meta_info=chunk.metadata,
                    vector_id=vector_id,
                    chunk_hash=chunk.metadata.get("chunk_hash"),
                    chunk_strategy=chunk_config["strategy"],
                    quality_score=chunk.metadata.get("quality_score")
                )
                self.db.add(db_chunk)
            
            await self.db.commit()
            
            logger.info(f"文档处理完成: dataset_id={dataset_id}, document_id={document_id}, chunks={len(chunks)}")
            
            return {
                "chunk_count": len(chunks),
                "vector_ids": vector_ids,
                "quality_metrics": {
                    "avg_chunk_size": quality_metrics.avg_chunk_size,
                    "avg_quality_score": quality_metrics.avg_quality_score,
                    "duplicate_chunks": quality_metrics.duplicate_chunks,
                    "low_quality_count": quality_metrics.low_quality_count
                }
            }
            
        except Exception as e:
            logger.error(f"文档处理失败: {str(e)}")
            await self.db.rollback()
            raise
    
    async def chat_with_rag(
        self,
        dataset_id: int,
        query: str,
        chat_history: Optional[List[tuple]] = None,
        stream: bool = True,
        llm_provider: str = "openai",
        llm_model: str = "gpt-4o-mini",
        llm_api_key: Optional[str] = None,
        llm_base_url: Optional[str] = None,
        custom_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        基于RAG的对话查询
        
        Args:
            dataset_id: 知识库ID
            query: 用户查询
            chat_history: 对话历史
            stream: 是否流式输出
            llm_provider: LLM提供商
            llm_model: LLM模型
            llm_api_key: LLM API密钥
            llm_base_url: LLM Base URL
            custom_prompt: 自定义提示词
            
        Yields:
            Dict: RAG响应
        """
        try:
            # 1. 获取配置
            config = await self.get_dataset_config(dataset_id)
            embedding_config = config["embedding_config"]
            retrieval_config = config["retrieval_config"]
            
            # 2. 创建Embedding
            embeddings = ConfigurableEmbeddingFactory.create_embeddings(
                provider=embedding_config["provider"],
                model=embedding_config["model"],
                api_key=embedding_config.get("api_key"),
                dimension=embedding_config.get("dimension")
            )
            
            # 3. 获取向量存储
            collection_name = f"dataset_{dataset_id}"
            vector_store = self.vector_store_service.get_vector_store(
                collection_name=collection_name,
                embeddings=embeddings
            )
            
            # 4. 获取文档列表（用于混合检索）
            result = await self.db.execute(
                select(DocumentChunk).where(DocumentChunk.dataset_id == dataset_id)
            )
            db_chunks = result.scalars().all()
            documents = [
                Document(page_content=chunk.content, metadata=chunk.meta_info or {})
                for chunk in db_chunks
            ]
            
            # 5. 创建检索器
            retrieval_strategy = RetrieverStrategy(retrieval_config.get("strategy", "hybrid"))
            retriever_manager = RetrieverManager(
                vector_store=vector_store,
                embeddings=embeddings,
                documents=documents if retrieval_strategy in [RetrieverStrategy.HYBRID, RetrieverStrategy.BM25] else None
            )
            
            retriever = retriever_manager.get_retriever(
                strategy=retrieval_strategy,
                search_kwargs=retrieval_config.get("search_kwargs", {"k": 6}),
                weights=retrieval_config.get("weights", [0.5, 0.5]) if retrieval_strategy == RetrieverStrategy.HYBRID else None
            )
            
            # 6. 创建LLM
            llm = LangChainClientFactory.create_chat_model(
                provider=llm_provider,
                model=llm_model,
                api_key=llm_api_key,
                base_url=llm_base_url,
                streaming=stream
            )
            
            # 7. 创建RAG链
            rag_chain = RAGChainFactory.create_chain(
                llm=llm,
                retriever=retriever,
                mode=RAGMode.CONVERSATIONAL,
                use_lcel=True,  # 使用现代LCEL实现
                system_prompt=custom_prompt
            )
            
            # 8. 执行查询
            if stream:
                # 流式输出
                async for chunk in rag_chain.astream(query, chat_history=chat_history):
                    yield {
                        "type": "content",
                        "data": {"content": chunk}
                    }
            else:
                # 非流式输出
                answer = await rag_chain.arun(query, chat_history=chat_history)
                yield {
                    "type": "answer",
                    "data": {"content": answer}
                }
            
            logger.info(f"RAG对话完成: dataset_id={dataset_id}, query={query[:50]}...")
            
        except Exception as e:
            logger.error(f"RAG对话失败: {str(e)}")
            yield {
                "type": "error",
                "data": {"message": f"RAG查询失败: {str(e)}"}
            }
    
    async def search_documents(
        self,
        dataset_id: int,
        query: str,
        k: int = 4,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索相关文档
        
        Args:
            dataset_id: 知识库ID
            query: 查询文本
            k: 返回结果数量
            score_threshold: 分数阈值
            
        Returns:
            List[Dict]: 相关文档列表
        """
        try:
            # 获取配置
            config = await self.get_dataset_config(dataset_id)
            embedding_config = config["embedding_config"]
            
            # 创建Embedding
            embeddings = ConfigurableEmbeddingFactory.create_embeddings(
                provider=embedding_config["provider"],
                model=embedding_config["model"],
                api_key=embedding_config.get("api_key")
            )
            
            # 搜索
            collection_name = f"dataset_{dataset_id}"
            results = await self.vector_store_service.similarity_search_with_score(
                collection_name=collection_name,
                query=query,
                embeddings=embeddings,
                k=k
            )
            
            # 格式化结果
            documents = []
            for doc, score in results:
                if score_threshold is None or score >= score_threshold:
                    documents.append({
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "score": score
                    })
            
            return documents
            
        except Exception as e:
            logger.error(f"文档搜索失败: {str(e)}")
            raise








