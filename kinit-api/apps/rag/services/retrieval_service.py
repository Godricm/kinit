#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/12
# @File           : retrieval_service.py
# @IDE            : PyCharm
# @desc           : RAG 检索服务

from typing import List, Dict, Any, Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from .document_processor import DocumentProcessor
from ..crud.dataset import DatasetDal
from ..crud.document import DocumentDal
from ..models.dataset import Dataset


class RetrievalService:
    """
    RAG 检索服务
    负责根据查询检索相关文档分段
    """

    def __init__(self, db: AsyncSession):
        """
        初始化检索服务

        Args:
            db: 数据库会话
        """
        self.db = db
        self.dataset_dal = DatasetDal(db)
        self.document_dal = DocumentDal(db)

    async def retrieve(
        self,
        dataset_ids: List[int],
        query: str,
        top_k: int = 4,
        score_threshold: float = 0.7,
        embedding_provider: str = "openai",
        embedding_model: str = None,
        embedding_api_key: str = None,
        embedding_base_url: str = None,
        qdrant_host: str = "localhost",
        qdrant_port: int = 6333
    ) -> List[Dict[str, Any]]:
        """
        从多个知识库检索相关文档

        Args:
            dataset_ids: 知识库 ID 列表
            query: 查询文本
            top_k: 每个知识库返回的最大结果数
            score_threshold: 相似度阈值（0-1）
            embedding_provider: Embedding 提供商
            embedding_model: Embedding 模型
            embedding_api_key: API 密钥
            embedding_base_url: API 基础 URL
            qdrant_host: Qdrant 主机
            qdrant_port: Qdrant 端口

        Returns:
            检索结果列表，按相似度排序
        """
        if not query or not dataset_ids:
            return []

        try:
            all_results = []

            # 遍历每个知识库进行检索
            for dataset_id in dataset_ids:
                # 1. 检查知识库是否存在
                dataset = await self.dataset_dal.get_data(
                    dataset_id,
                    v_schema=None,
                    v_return_none=True
                )
                if not dataset:
                    logger.warning(f"知识库不存在: {dataset_id}")
                    continue

                # 2. 获取知识库配置（优先使用知识库的 embedding_config，其次使用传入参数）
                embed_config = dataset.embedding_config or {}
                provider = (
                    embed_config.get('provider') or 
                    dataset.embedding_model_provider or 
                    embedding_provider
                )
                model = (
                    embed_config.get('model') or 
                    embed_config.get('model_id') or 
                    dataset.embedding_model or 
                    embedding_model
                )
                api_key = embed_config.get('api_key') or embedding_api_key
                api_base = embed_config.get('api_base') or embedding_base_url
                
                # 获取检索配置（优先使用传入参数，其次使用知识库配置）
                retrieval_config = dataset.retrieval_config or {}
                final_top_k = top_k if top_k != 4 else retrieval_config.get('top_k', top_k)
                final_score_threshold = score_threshold if score_threshold != 0.7 else retrieval_config.get('score_threshold', score_threshold)

                # 3. 创建文档处理器（包含检索功能）
                processor = DocumentProcessor(
                    embedding_provider=provider,
                    embedding_model=model,
                    embedding_api_key=api_key,
                    embedding_base_url=api_base,
                    qdrant_host=qdrant_host,
                    qdrant_port=qdrant_port
                )

                # 4. 执行检索
                results = await processor.search_similar(
                    dataset_id=dataset_id,
                    query=query,
                    limit=final_top_k,
                    score_threshold=final_score_threshold
                )

                # 5. 丰富结果信息（添加知识库和文档信息）
                for result in results:
                    result['dataset_id'] = dataset_id
                    result['dataset_name'] = dataset.name
                    
                    # 查询文档信息
                    doc_id = result.get('payload', {}).get('document_id')
                    if doc_id:
                        doc = await self.document_dal.get_data(
                            doc_id,
                            v_schema=None,
                            v_return_none=True
                        )
                        if doc:
                            result['document_name'] = doc.name
                            result['document_file_name'] = doc.file_name

                all_results.extend(results)

            # 6. 按相似度排序并限制结果数量
            all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
            return all_results[:top_k * len(dataset_ids)]

        except Exception as e:
            logger.error(f"检索失败: {str(e)}")
            return []

    async def retrieve_from_app(
        self,
        app_id: int,
        query: str,
        top_k: int = 4,
        score_threshold: float = 0.7,
        embedding_provider: str = "openai",
        embedding_model: str = None,
        embedding_api_key: str = None,
        embedding_base_url: str = None,
        qdrant_host: str = "localhost",
        qdrant_port: int = 6333
    ) -> List[Dict[str, Any]]:
        """
        根据应用配置检索相关文档

        Args:
            app_id: 应用 ID
            query: 查询文本
            top_k: 返回的最大结果数
            score_threshold: 相似度阈值
            embedding_provider: Embedding 提供商
            embedding_model: Embedding 模型
            embedding_api_key: API 密钥
            embedding_base_url: API 基础 URL
            qdrant_host: Qdrant 主机
            qdrant_port: Qdrant 端口

        Returns:
            检索结果列表
        """
        try:
            # 1. 获取应用配置的知识库
            from apps.llm.crud.app import AppDal
            app = await AppDal(self.db).get_data(app_id, v_schema=None, v_return_none=True)
            
            if not app:
                logger.warning(f"应用不存在: {app_id}")
                return []

            # 2. 从应用配置中获取知识库 ID 列表
            # 假设应用配置中有 "dataset_ids" 字段
            dataset_ids = app.config.get("dataset_ids", []) if app.config else []
            
            if not dataset_ids:
                logger.info(f"应用 {app_id} 未配置知识库")
                return []

            # 3. 执行检索
            return await self.retrieve(
                dataset_ids=dataset_ids,
                query=query,
                top_k=top_k,
                score_threshold=score_threshold,
                embedding_provider=embedding_provider,
                embedding_model=embedding_model,
                embedding_api_key=embedding_api_key,
                embedding_base_url=embedding_base_url,
                qdrant_host=qdrant_host,
                qdrant_port=qdrant_port
            )

        except Exception as e:
            logger.error(f"应用检索失败: {str(e)}")
            return []

    def format_retrieval_context(self, results: List[Dict[str, Any]]) -> str:
        """
        将检索结果格式化为上下文文本

        Args:
            results: 检索结果列表

        Returns:
            格式化的上下文文本
        """
        if not results:
            return ""

        context_parts = []
        for idx, result in enumerate(results, 1):
            payload = result.get('payload', {})
            content = payload.get('content', '')
            score = result.get('score', 0)
            doc_name = result.get('document_name', '未知文档')
            dataset_name = result.get('dataset_name', '未知知识库')

            # 格式化单个结果
            context_part = f"""
[参考 {idx}] (来源: {dataset_name} / {doc_name}, 相似度: {score:.2f})
{content}
"""
            context_parts.append(context_part.strip())

        # 组合所有结果
        context = "\n\n".join(context_parts)
        
        # 添加头部说明
        header = f"## 参考文档 ({len(results)} 条)\n"
        
        return header + context










