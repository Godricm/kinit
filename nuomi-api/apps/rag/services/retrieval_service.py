#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/12
# @File           : retrieval_service.py
# @IDE            : PyCharm
# @desc           : RAG 检索服务（支持多种检索策略）

import re
from typing import List, Dict, Any, Optional
from collections import defaultdict
import math
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from .document_processor import DocumentProcessor
from ..crud.dataset import DatasetDal
from ..crud.document import DocumentDal
from ..crud.chunk import ChunkDal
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
        qdrant_port: int = 6333,
        strategy: str = "vector",
        bm25_weight: float = 0.3,
        rerank_enabled: bool = False,
        rerank_model: str = None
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
            strategy: 检索策略（vector/hybrid/multi_query）
            bm25_weight: 混合检索中 BM25 的权重（0-1）
            rerank_enabled: 是否启用重排序
            rerank_model: 重排序模型

        Returns:
            检索结果列表，按相似度排序
        """
        if not query or not dataset_ids:
            return []
        
        results = []
        
        # 根据策略选择检索方式
        if strategy == "hybrid":
            results = await self._hybrid_retrieve(
                dataset_ids=dataset_ids,
                query=query,
                top_k=top_k * 2 if rerank_enabled else top_k,  # 重排序时多获取一些
                score_threshold=score_threshold,
                embedding_provider=embedding_provider,
                embedding_model=embedding_model,
                embedding_api_key=embedding_api_key,
                embedding_base_url=embedding_base_url,
                qdrant_host=qdrant_host,
                qdrant_port=qdrant_port,
                bm25_weight=bm25_weight
            )
        elif strategy == "multi_query":
            results = await self._multi_query_retrieve(
                dataset_ids=dataset_ids,
                query=query,
                top_k=top_k * 2 if rerank_enabled else top_k,
                score_threshold=score_threshold,
                embedding_provider=embedding_provider,
                embedding_model=embedding_model,
                embedding_api_key=embedding_api_key,
                embedding_base_url=embedding_base_url,
                qdrant_host=qdrant_host,
                qdrant_port=qdrant_port
            )
        else:
            # 默认向量检索（在下面的 try 块中处理）
            pass
        
        # 如果已经有结果（hybrid 或 multi_query），应用重排序后返回
        if results:
            if rerank_enabled and rerank_model:
                results = await self._rerank_results(query, results, rerank_model, top_k)
            return results[:top_k]
        
        # 默认向量检索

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

            # 6. 按相似度排序
            all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
            
            # 7. 应用重排序（如果启用）
            if rerank_enabled and rerank_model and all_results:
                all_results = await self._rerank_results(query, all_results, rerank_model, top_k)
            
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

    async def _hybrid_retrieve(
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
        qdrant_port: int = 6333,
        bm25_weight: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        混合检索（向量检索 + BM25 关键词检索）
        
        通过 RRF (Reciprocal Rank Fusion) 算法合并两种检索结果
        """
        logger.info(f"使用混合检索策略, bm25_weight={bm25_weight}")
        
        try:
            # 1. 执行向量检索（多获取一些结果用于融合）
            vector_results = await self._vector_retrieve_internal(
                dataset_ids=dataset_ids,
                query=query,
                top_k=top_k * 2,
                score_threshold=score_threshold * 0.8,  # 稍微降低阈值
                embedding_provider=embedding_provider,
                embedding_model=embedding_model,
                embedding_api_key=embedding_api_key,
                embedding_base_url=embedding_base_url,
                qdrant_host=qdrant_host,
                qdrant_port=qdrant_port
            )
            
            # 2. 执行 BM25 检索
            bm25_results = await self._bm25_retrieve(
                dataset_ids=dataset_ids,
                query=query,
                top_k=top_k * 2
            )
            
            # 3. 使用 RRF 合并结果
            merged_results = self._rrf_merge(
                vector_results=vector_results,
                bm25_results=bm25_results,
                vector_weight=1 - bm25_weight,
                bm25_weight=bm25_weight
            )
            
            # 4. 过滤和排序
            filtered_results = [
                r for r in merged_results 
                if r.get('score', 0) >= score_threshold
            ]
            
            return filtered_results[:top_k]
            
        except Exception as e:
            logger.error(f"混合检索失败: {str(e)}")
            # 回退到纯向量检索
            return await self._vector_retrieve_internal(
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

    async def _vector_retrieve_internal(
        self,
        dataset_ids: List[int],
        query: str,
        top_k: int,
        score_threshold: float,
        embedding_provider: str,
        embedding_model: str,
        embedding_api_key: str,
        embedding_base_url: str,
        qdrant_host: str,
        qdrant_port: int
    ) -> List[Dict[str, Any]]:
        """内部向量检索方法"""
        all_results = []
        
        for dataset_id in dataset_ids:
            try:
                dataset = await self.dataset_dal.get_data(
                    dataset_id,
                    v_schema=None,
                    v_return_none=True
                )
                if not dataset:
                    continue
                
                embed_config = dataset.embedding_config or {}
                retrieval_config = dataset.retrieval_config or {}
                
                provider = embed_config.get('provider') or embedding_provider
                model = embed_config.get('model') or embedding_model
                api_key = embed_config.get('api_key') or embedding_api_key
                api_base = embed_config.get('api_base') or embedding_base_url
                final_top_k = top_k if top_k != 4 else retrieval_config.get('top_k', top_k)
                final_score_threshold = score_threshold if score_threshold != 0.7 else retrieval_config.get('score_threshold', score_threshold)

                processor = DocumentProcessor(
                    embedding_provider=provider,
                    embedding_model=model,
                    embedding_api_key=api_key,
                    embedding_base_url=api_base,
                    qdrant_host=qdrant_host,
                    qdrant_port=qdrant_port
                )

                results = await processor.search_similar(
                    dataset_id=dataset_id,
                    query=query,
                    limit=final_top_k,
                    score_threshold=final_score_threshold
                )

                for result in results:
                    result['dataset_id'] = dataset_id
                    result['dataset_name'] = dataset.name
                    doc_id = result.get('payload', {}).get('document_id')
                    if doc_id:
                        doc = await self.document_dal.get_data(doc_id, v_schema=None, v_return_none=True)
                        if doc:
                            result['document_name'] = doc.name

                all_results.extend(results)
                
            except Exception as e:
                logger.error(f"向量检索知识库 {dataset_id} 失败: {str(e)}")
                continue
        
        all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
        return all_results

    async def _bm25_retrieve(
        self,
        dataset_ids: List[int],
        query: str,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        BM25 关键词检索
        
        基于 TF-IDF 变体的经典信息检索算法
        """
        try:
            chunk_dal = ChunkDal(self.db)
            
            # 分词（简单的中英文分词）
            query_terms = self._tokenize(query)
            if not query_terms:
                return []
            
            all_results = []
            
            for dataset_id in dataset_ids:
                # 获取该知识库的所有分段
                chunks = await chunk_dal.get_chunks_by_dataset(dataset_id)
                
                if not chunks:
                    continue
                
                # 计算 BM25 分数
                chunk_scores = []
                for chunk in chunks:
                    content = chunk.content or ""
                    score = self._calculate_bm25_score(query_terms, content, chunks)
                    if score > 0:
                        chunk_scores.append({
                            'id': str(chunk.id),
                            'score': score,
                            'payload': {
                                'content': content,
                                'document_id': chunk.document_id,
                                'position': chunk.position
                            },
                            'dataset_id': dataset_id
                        })
                
                # 获取知识库名称
                dataset = await self.dataset_dal.get_data(dataset_id, v_schema=None, v_return_none=True)
                dataset_name = dataset.name if dataset else "未知"
                
                # 添加知识库信息
                for result in chunk_scores:
                    result['dataset_name'] = dataset_name
                    doc_id = result['payload'].get('document_id')
                    if doc_id:
                        doc = await self.document_dal.get_data(doc_id, v_schema=None, v_return_none=True)
                        if doc:
                            result['document_name'] = doc.name
                
                all_results.extend(chunk_scores)
            
            # 排序并返回
            all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
            return all_results[:top_k]
            
        except Exception as e:
            logger.error(f"BM25 检索失败: {str(e)}")
            return []

    def _tokenize(self, text: str) -> List[str]:
        """简单分词（支持中英文）"""
        # 移除标点
        text = re.sub(r'[^\w\s]', ' ', text)
        # 按空格和中文字符分词
        tokens = []
        current_word = ""
        
        for char in text:
            if '\u4e00' <= char <= '\u9fff':  # 中文字符
                if current_word:
                    tokens.append(current_word.lower())
                    current_word = ""
                tokens.append(char)
            elif char.isalnum():
                current_word += char
            else:
                if current_word:
                    tokens.append(current_word.lower())
                    current_word = ""
        
        if current_word:
            tokens.append(current_word.lower())
        
        # 过滤停用词和短词
        stop_words = {'的', '是', '在', '了', '和', '与', 'the', 'a', 'an', 'is', 'are', 'was', 'were'}
        return [t for t in tokens if t and len(t) > 1 and t not in stop_words]

    def _calculate_bm25_score(
        self, 
        query_terms: List[str], 
        document: str, 
        all_documents: list,
        k1: float = 1.5, 
        b: float = 0.75
    ) -> float:
        """
        计算 BM25 分数
        
        BM25 = Σ IDF(qi) * (f(qi, D) * (k1 + 1)) / (f(qi, D) + k1 * (1 - b + b * |D|/avgdl))
        """
        doc_tokens = self._tokenize(document)
        if not doc_tokens:
            return 0.0
        
        # 计算平均文档长度
        total_length = sum(len(self._tokenize(d.content or "")) for d in all_documents)
        avg_doc_length = total_length / len(all_documents) if all_documents else 1
        
        doc_length = len(doc_tokens)
        doc_freq = defaultdict(int)
        for token in doc_tokens:
            doc_freq[token] += 1
        
        score = 0.0
        N = len(all_documents)
        
        for term in query_terms:
            if term not in doc_freq:
                continue
            
            # 计算 IDF
            df = sum(1 for d in all_documents if term in self._tokenize(d.content or ""))
            idf = math.log((N - df + 0.5) / (df + 0.5) + 1)
            
            # 计算 TF 部分
            tf = doc_freq[term]
            tf_component = (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * doc_length / avg_doc_length))
            
            score += idf * tf_component
        
        # 归一化到 0-1 范围
        max_possible_score = len(query_terms) * 3  # 估算最大分数
        normalized_score = min(score / max_possible_score, 1.0) if max_possible_score > 0 else 0
        
        return normalized_score

    def _rrf_merge(
        self,
        vector_results: List[Dict[str, Any]],
        bm25_results: List[Dict[str, Any]],
        vector_weight: float = 0.7,
        bm25_weight: float = 0.3,
        k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        RRF (Reciprocal Rank Fusion) 合并两种检索结果
        
        RRF 公式: score = Σ 1 / (k + rank)
        """
        # 构建 ID 到结果的映射
        result_map = {}
        
        # 处理向量结果
        for rank, result in enumerate(vector_results):
            result_id = result.get('id') or f"{result.get('payload', {}).get('document_id')}_{result.get('payload', {}).get('position')}"
            rrf_score = vector_weight * (1 / (k + rank + 1))
            
            if result_id in result_map:
                result_map[result_id]['rrf_score'] += rrf_score
            else:
                result_map[result_id] = {
                    **result,
                    'rrf_score': rrf_score,
                    'vector_rank': rank + 1,
                    'bm25_rank': None
                }
        
        # 处理 BM25 结果
        for rank, result in enumerate(bm25_results):
            result_id = result.get('id') or f"{result.get('payload', {}).get('document_id')}_{result.get('payload', {}).get('position')}"
            rrf_score = bm25_weight * (1 / (k + rank + 1))
            
            if result_id in result_map:
                result_map[result_id]['rrf_score'] += rrf_score
                result_map[result_id]['bm25_rank'] = rank + 1
            else:
                result_map[result_id] = {
                    **result,
                    'rrf_score': rrf_score,
                    'vector_rank': None,
                    'bm25_rank': rank + 1
                }
        
        # 转换 RRF 分数为最终分数（归一化）
        merged = list(result_map.values())
        if merged:
            max_rrf = max(r['rrf_score'] for r in merged)
            for r in merged:
                r['score'] = r['rrf_score'] / max_rrf if max_rrf > 0 else 0
        
        # 按分数排序
        merged.sort(key=lambda x: x.get('score', 0), reverse=True)
        
        return merged

    async def _multi_query_retrieve(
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
        qdrant_port: int = 6333,
        query_count: int = 3
    ) -> List[Dict[str, Any]]:
        """
        多查询检索
        
        生成多个相关查询以提升召回率
        """
        logger.info(f"使用多查询检索策略, query_count={query_count}")
        
        # 生成查询变体
        query_variants = self._generate_query_variants(query, query_count)
        logger.info(f"生成 {len(query_variants)} 个查询变体")
        
        # 对每个变体执行检索
        all_results = []
        seen_ids = set()
        
        for variant in query_variants:
            results = await self._vector_retrieve_internal(
                dataset_ids=dataset_ids,
                query=variant,
                top_k=top_k,
                score_threshold=score_threshold * 0.9,  # 稍微降低阈值
                embedding_provider=embedding_provider,
                embedding_model=embedding_model,
                embedding_api_key=embedding_api_key,
                embedding_base_url=embedding_base_url,
                qdrant_host=qdrant_host,
                qdrant_port=qdrant_port
            )
            
            # 去重
            for result in results:
                result_id = result.get('id') or f"{result.get('payload', {}).get('document_id')}_{result.get('payload', {}).get('position')}"
                if result_id not in seen_ids:
                    seen_ids.add(result_id)
                    all_results.append(result)
        
        # 排序并返回
        all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
        return all_results[:top_k]

    def _generate_query_variants(self, query: str, count: int = 3) -> List[str]:
        """
        生成查询变体
        
        简单的规则生成，实际生产环境可用 LLM 生成更好的变体
        """
        variants = [query]  # 原始查询
        
        # 变体1: 添加问号
        if not query.endswith('?') and not query.endswith('？'):
            variants.append(query + '？')
        
        # 变体2: 简化查询（移除常见修饰词）
        simplified = re.sub(r'(请问|如何|怎么|什么是|为什么|能不能|可以)', '', query)
        if simplified and simplified != query:
            variants.append(simplified.strip())
        
        # 变体3: 关键词提取
        keywords = self._tokenize(query)
        if len(keywords) > 2:
            # 保留最重要的关键词
            keyword_query = ' '.join(keywords[:min(5, len(keywords))])
            if keyword_query != query:
                variants.append(keyword_query)
        
        return variants[:count]

    async def _rerank_results(
        self,
        query: str,
        results: List[Dict[str, Any]],
        rerank_model: str,
        top_k: int
    ) -> List[Dict[str, Any]]:
        """
        使用重排序模型对检索结果重新排序
        
        Args:
            query: 查询文本
            results: 检索结果列表
            rerank_model: 重排序模型名称
            top_k: 返回的最大结果数
            
        Returns:
            重排序后的结果列表
        """
        if not results:
            return results
        
        logger.info(f"开始重排序，模型: {rerank_model}, 结果数: {len(results)}")
        
        try:
            # 提取文档内容
            documents = []
            for result in results:
                content = result.get('payload', {}).get('content', '')
                documents.append(content)
            
            # 尝试使用不同的重排序方式
            reranked_scores = await self._compute_rerank_scores(query, documents, rerank_model)
            
            if reranked_scores:
                # 更新分数并重新排序
                for i, score in enumerate(reranked_scores):
                    if i < len(results):
                        # 保留原始分数作为参考
                        results[i]['original_score'] = results[i].get('score', 0)
                        results[i]['score'] = score
                        results[i]['reranked'] = True
                
                results.sort(key=lambda x: x.get('score', 0), reverse=True)
                logger.info(f"重排序完成")
            else:
                logger.warning("重排序计算失败，使用原始排序")
            
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"重排序失败: {str(e)}")
            return results[:top_k]

    async def _compute_rerank_scores(
        self,
        query: str,
        documents: List[str],
        rerank_model: str
    ) -> List[float]:
        """
        计算重排序分数
        
        支持多种重排序方式：
        1. Cross-Encoder 模型（本地）
        2. Cohere Rerank API
        3. 简单的关键词匹配（降级方案）
        """
        scores = []
        
        # 方式1: 尝试使用 sentence-transformers 的 CrossEncoder
        try:
            from sentence_transformers import CrossEncoder
            
            # 常用的中文重排序模型
            model_map = {
                'bge-reranker-base': 'BAAI/bge-reranker-base',
                'bge-reranker-large': 'BAAI/bge-reranker-large',
                'bge-reranker-v2-m3': 'BAAI/bge-reranker-v2-m3',
            }
            
            model_name = model_map.get(rerank_model, rerank_model)
            model = CrossEncoder(model_name)
            
            # 构建查询-文档对
            pairs = [[query, doc] for doc in documents]
            
            # 计算分数
            raw_scores = model.predict(pairs)
            
            # 归一化到 0-1
            min_score = min(raw_scores)
            max_score = max(raw_scores)
            if max_score > min_score:
                scores = [(s - min_score) / (max_score - min_score) for s in raw_scores]
            else:
                scores = [0.5] * len(raw_scores)
            
            return scores
            
        except ImportError:
            logger.warning("sentence-transformers 未安装，使用简单重排序")
        except Exception as e:
            logger.warning(f"CrossEncoder 重排序失败: {e}")
        
        # 方式2: 简单的关键词匹配重排序（降级方案）
        try:
            query_terms = set(self._tokenize(query))
            
            for doc in documents:
                doc_terms = set(self._tokenize(doc))
                
                # 计算 Jaccard 相似度
                if query_terms and doc_terms:
                    intersection = len(query_terms & doc_terms)
                    union = len(query_terms | doc_terms)
                    score = intersection / union if union > 0 else 0
                else:
                    score = 0
                
                scores.append(score)
            
            return scores
            
        except Exception as e:
            logger.error(f"简单重排序也失败: {e}")
            return []


