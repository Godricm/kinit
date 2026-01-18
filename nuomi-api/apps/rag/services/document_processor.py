#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : document_processor.py
# @IDE            : PyCharm
# @desc           : 文档处理服务（整合提取、分段、向量化）

from typing import Dict, Any, List
from loguru import logger

from .document_extractor import DocumentExtractor
from .text_chunker import TextChunker
from .text_cleaner import TextCleaner, get_cleaner
from .embedding_service import EmbeddingService
from .qdrant_service import QdrantService


class DocumentProcessor:
    """
    文档处理服务
    整合文档提取、分段、向量化的完整流程
    """

    def __init__(
        self,
        embedding_provider: str = "openai",
        embedding_model: str = None,
        embedding_api_key: str = None,
        embedding_base_url: str = None,
        qdrant_host: str = "localhost",
        qdrant_port: int = 6333,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        chunk_strategy: str = "recursive",
        cleaning_preset: str = "standard",
        cleaning_config: dict = None,
        batch_size: int = 100
    ):
        """
        初始化文档处理器

        Args:
            embedding_provider: Embedding 提供商
            embedding_model: Embedding 模型
            embedding_api_key: API 密钥
            embedding_base_url: API 基础 URL
            qdrant_host: Qdrant 主机
            qdrant_port: Qdrant 端口
            chunk_size: 分段大小
            chunk_overlap: 分段重叠
            chunk_strategy: 分块策略（recursive/markdown/semantic）
            cleaning_preset: 清洗预设（minimal/standard/aggressive）
            cleaning_config: 自定义清洗配置
            batch_size: 向量化批处理大小
        """
        self.extractor = DocumentExtractor()
        self.cleaner = get_cleaner(preset=cleaning_preset, custom_config=cleaning_config)
        self.chunker = TextChunker(
            chunk_size=chunk_size, 
            chunk_overlap=chunk_overlap,
            strategy=chunk_strategy
        )
        self.embedding_service = EmbeddingService(
            provider=embedding_provider,
            model=embedding_model,
            api_key=embedding_api_key,
            base_url=embedding_base_url
        )
        self.qdrant_service = QdrantService(host=qdrant_host, port=qdrant_port)
        self.batch_size = batch_size

    async def process_document(
        self,
        file_url: str,
        storage_type: str,
        dataset_id: int,
        document_id: int
    ) -> Dict[str, Any]:
        """
        处理文档（完整流程）

        Args:
            file_url: 文件 URL
            storage_type: 存储类型
            dataset_id: 知识库 ID
            document_id: 文档 ID

        Returns:
            处理结果
        """
        try:
            # 1. 提取文档内容
            logger.info(f"开始提取文档 {document_id}")
            extract_result = await self.extractor.extract_from_url(file_url, storage_type)
            content = extract_result['content']
            word_count = extract_result['word_count']
            metadata = extract_result['metadata']

            logger.info(f"文档提取完成，原始字数: {word_count}")

            # 2. 文本清洗
            logger.info(f"开始文本清洗")
            cleaned_content = self.cleaner.clean(content)
            cleaned_word_count = len(cleaned_content)
            
            logger.info(f"文本清洗完成，清洗后字数: {cleaned_word_count}")

            # 3. 文本分段
            logger.info(f"开始文本分段")
            chunks = self.chunker.chunk(cleaned_content, metadata)
            chunk_count = len(chunks)

            logger.info(f"文本分段完成，分段数: {chunk_count}")

            # 4. 向量化（支持批处理）
            logger.info(f"开始向量化，批处理大小: {self.batch_size}")
            chunk_texts = [chunk['content'] for chunk in chunks]
            
            # 分批处理大量文本
            vectors = []
            for i in range(0, len(chunk_texts), self.batch_size):
                batch = chunk_texts[i:i + self.batch_size]
                batch_vectors = await self.embedding_service.embed_batch(batch)
                vectors.extend(batch_vectors)
                logger.info(f"向量化进度: {min(i + self.batch_size, len(chunk_texts))}/{len(chunk_texts)}")

            logger.info(f"向量化完成，向量数: {len(vectors)}")

            # 4. 存储到 Qdrant
            logger.info(f"开始存储向量")
            collection_name = f"dataset_{dataset_id}"

            # 确保集合存在
            if not await self.qdrant_service.collection_exists(collection_name):
                vector_size = len(vectors[0])
                await self.qdrant_service.create_collection(
                    collection_name=collection_name,
                    vector_size=vector_size
                )

            # 准备 payload
            payloads = []
            for idx, chunk in enumerate(chunks):
                payload = {
                    'dataset_id': dataset_id,
                    'document_id': document_id,
                    'position': chunk['position'],
                    'content': chunk['content'],
                    'word_count': chunk['word_count'],
                    'metadata': chunk['metadata']
                }
                payloads.append(payload)

            # 插入向量
            vector_ids = await self.qdrant_service.upsert_vectors(
                collection_name=collection_name,
                vectors=vectors,
                payloads=payloads
            )

            logger.info(f"向量存储完成，存储数量: {len(vector_ids)}")

            return {
                'success': True,
                'word_count': word_count,
                'chunk_count': chunk_count,
                'vector_ids': vector_ids,
                'chunks': chunks  # 返回分段信息用于存储到数据库
            }

        except Exception as e:
            # 确保错误信息不为空
            error_msg = str(e) or repr(e) or type(e).__name__
            logger.error(f"文档处理失败: {error_msg}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                'success': False,
                'error': error_msg
            }

    async def search_similar(
        self,
        dataset_id: int,
        query: str,
        limit: int = 10,
        score_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        检索相似文本

        Args:
            dataset_id: 知识库 ID
            query: 查询文本
            limit: 返回结果数量
            score_threshold: 相似度阈值

        Returns:
            检索结果列表
        """
        try:
            # 1. 将查询文本向量化
            query_vector = await self.embedding_service.embed_text(query)

            # 2. 在 Qdrant 中检索
            collection_name = f"dataset_{dataset_id}"
            results = await self.qdrant_service.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                filters={'dataset_id': dataset_id}
            )

            return results

        except Exception as e:
            logger.error(f"检索失败: {str(e)}")
            return []

    async def delete_document_vectors(self, dataset_id: int, document_id: int):
        """
        删除文档的所有向量

        Args:
            dataset_id: 知识库 ID
            document_id: 文档 ID
        """
        try:
            collection_name = f"dataset_{dataset_id}"
            await self.qdrant_service.delete_by_filter(
                collection_name=collection_name,
                filters={'document_id': document_id}
            )
            logger.info(f"已删除文档 {document_id} 的向量")
        except Exception as e:
            logger.error(f"删除向量失败: {str(e)}")

