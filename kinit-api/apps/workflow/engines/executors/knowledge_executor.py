#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : knowledge_executor.py
# @IDE            : PyCharm
# @desc           : 知识库检索节点执行器

from typing import Dict, Any, List
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("knowledge_retrieval")
class KnowledgeRetrievalNodeExecutor(BaseNodeExecutor):
    """
    知识库检索节点执行器
    
    从知识库中检索相关文档
    """
    
    node_type = "knowledge_retrieval"
    
    async def execute(self) -> NodeExecutionResult:
        """执行知识库检索"""
        try:
            dataset_ids = self.node_config.get("dataset_ids", [])
            query_variable = self.node_config.get("query_variable", "")
            top_k = self.node_config.get("top_k", 4)
            score_threshold = self.node_config.get("score_threshold", 0.7)
            
            if not dataset_ids:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="未配置知识库"
                )
            
            # 解析查询变量
            query = self.resolve_variable(query_variable)
            
            if not query:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="查询内容为空"
                )
            
            # 获取数据库会话
            db = self.variable_pool.get_system_var("db")
            
            if not db:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="无法获取数据库会话"
                )
            
            # 调用 RAG 检索服务
            from apps.rag.services.retrieval_service import RetrievalService
            from apps.rag.crud.dataset import DatasetDal
            from application import settings
            
            # 获取第一个知识库的配置
            dataset_dal = DatasetDal(db)
            first_dataset = await dataset_dal.get_data(
                dataset_ids[0], 
                v_schema=None, 
                v_return_none=True
            )
            
            if not first_dataset:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error=f"找不到知识库: {dataset_ids[0]}"
                )
            
            # 获取 Embedding 配置
            embed_config = first_dataset.embedding_config or {}
            embedding_provider = embed_config.get('provider', 'openai')
            embedding_model = embed_config.get('model')
            embedding_api_key = embed_config.get('api_key')
            embedding_base_url = embed_config.get('api_base')
            
            # 获取检索配置
            retrieval_config = first_dataset.retrieval_config or {}
            strategy = retrieval_config.get("strategy", "vector")
            
            # 执行检索
            retrieval_service = RetrievalService(db)
            results = await retrieval_service.retrieve(
                dataset_ids=dataset_ids,
                query=query,
                top_k=top_k,
                score_threshold=score_threshold,
                embedding_provider=embedding_provider,
                embedding_model=embedding_model,
                embedding_api_key=embedding_api_key,
                embedding_base_url=embedding_base_url,
                qdrant_host=getattr(settings, 'QDRANT_HOST', 'localhost'),
                qdrant_port=getattr(settings, 'QDRANT_PORT', 6333),
                strategy=strategy
            )
            
            # 格式化结果
            context_parts = []
            sources = []
            
            for i, result in enumerate(results):
                content = result.get("content", "")
                score = result.get("score", 0)
                metadata = result.get("metadata", {})
                
                context_parts.append(f"[{i+1}] {content}")
                sources.append({
                    "content": content,
                    "score": score,
                    "document_name": metadata.get("document_name", ""),
                    "dataset_name": metadata.get("dataset_name", "")
                })
            
            context = "\n\n".join(context_parts)
            
            return NodeExecutionResult(
                success=True,
                outputs={
                    "context": context,
                    "sources": sources,
                    "result_count": len(results)
                },
                metadata={
                    "query": query,
                    "dataset_ids": dataset_ids,
                    "top_k": top_k
                }
            )
            
        except Exception as e:
            logger.error(f"知识库检索失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

