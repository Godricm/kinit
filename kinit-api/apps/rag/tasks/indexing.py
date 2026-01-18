#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : indexing.py
# @IDE            : PyCharm
# @desc           : 文档索引任务

from celery import Task
from loguru import logger
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from core.celery_app import celery_app
from application import settings
from apps.rag.services.document_processor import DocumentProcessor
from apps.rag.crud.document import DocumentDal
from apps.rag.crud.dataset import DatasetDal
from apps.rag import models


class DatabaseTask(Task):
    """
    带数据库会话的任务基类
    """
    _engine = None
    _session_factory = None

    @property
    def engine(self):
        if self._engine is None:
            self._engine = create_async_engine(
                settings.SQLALCHEMY_DATABASE_URL,
                echo=False,
                pool_pre_ping=True,
                pool_recycle=3600
            )
        return self._engine

    @property
    def session_factory(self):
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
        return self._session_factory

    async def get_session(self) -> AsyncSession:
        """获取数据库会话"""
        async with self.session_factory() as session:
            yield session


@celery_app.task(bind=True, base=DatabaseTask, name='apps.rag.tasks.indexing.index_document')
def index_document_task(
    self,
    document_id: int,
    embedding_provider: str = None,
    embedding_api_key: str = None,
    embedding_model: str = None,
    embedding_api_base: str = None
):
    """
    文档索引任务（Celery 任务入口，同步）

    Args:
        document_id: 文档 ID
        embedding_provider: Embedding 提供商
        embedding_api_key: API 密钥
        embedding_model: Embedding 模型名称
        embedding_api_base: 自定义 API 地址
    """
    import asyncio
    
    # 在 Celery Worker 中运行异步任务
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        # 如果没有事件循环，创建一个新的
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(
        _index_document_async(
            self, document_id, embedding_provider, embedding_api_key,
            embedding_model, embedding_api_base
        )
    )


async def _index_document_async(
    task: DatabaseTask,
    document_id: int,
    embedding_provider: str = None,
    embedding_api_key: str = None,
    embedding_model: str = None,
    embedding_api_base: str = None
):
    """
    文档索引任务（异步实现）

    Args:
        task: Celery 任务实例
        document_id: 文档 ID
        embedding_provider: Embedding 提供商
        embedding_api_key: API 密钥
        embedding_model: Embedding 模型名称
        embedding_api_base: 自定义 API 地址
    """
    async with task.session_factory() as db:
        try:
            logger.info(f"开始索引文档 ID: {document_id}")

            # 1. 获取文档信息
            doc_dal = DocumentDal(db)
            doc_obj = await doc_dal.get_data(document_id, v_schema=None, v_return_none=True)
            
            if not doc_obj:
                logger.error(f"文档不存在: {document_id}")
                return {'success': False, 'error': '文档不存在'}

            # 2. 更新状态为 indexing
            await doc_dal.update_indexing_status(document_id, status="indexing")
            await db.commit()

            # 3. 获取知识库信息（获取 embedding 配置）
            dataset_dal = DatasetDal(db)
            dataset_obj = await dataset_dal.get_data(doc_obj.dataset_id, v_schema=None, v_return_none=True)
            
            if not dataset_obj:
                logger.error(f"知识库不存在: {doc_obj.dataset_id}")
                await doc_dal.update_indexing_status(
                    document_id,
                    status="error",
                    error="知识库不存在"
                )
                await db.commit()
                return {'success': False, 'error': '知识库不存在'}

            # 4. 初始化文档处理器
            # 优先使用传入的参数，其次使用知识库的 embedding_config，最后使用全局配置
            embed_config = dataset_obj.embedding_config or {}
            
            final_provider = (
                embedding_provider or 
                embed_config.get('provider') or 
                dataset_obj.embedding_model_provider or 
                "openai"
            )
            final_model = (
                embedding_model or 
                embed_config.get('model') or 
                embed_config.get('model_id') or 
                dataset_obj.embedding_model
            )
            final_api_key = (
                embedding_api_key or 
                embed_config.get('api_key') or 
                getattr(settings, 'OPENAI_API_KEY', None)
            )
            final_api_base = (
                embedding_api_base or 
                embed_config.get('api_base') or 
                getattr(settings, 'OPENAI_BASE_URL', None)
            )
            
            logger.info(f"使用 Embedding 配置: provider={final_provider}, model={final_model}")
            
            # 从知识库配置获取分段参数
            chunk_config = dataset_obj.chunk_config or {}
            chunk_size = chunk_config.get('chunk_size', 500)
            chunk_overlap = chunk_config.get('chunk_overlap', 50)
            chunk_strategy = chunk_config.get('strategy', 'recursive')
            
            # 获取清洗配置
            cleaning_preset = chunk_config.get('cleaning_preset', 'standard')
            cleaning_config = chunk_config.get('cleaning_config', None)
            
            # 获取高级配置
            batch_size = embed_config.get('batch_size', 100)
            
            logger.info(f"使用分段配置: strategy={chunk_strategy}, chunk_size={chunk_size}, chunk_overlap={chunk_overlap}")
            logger.info(f"使用清洗配置: preset={cleaning_preset}")
            
            processor = DocumentProcessor(
                embedding_provider=final_provider,
                embedding_model=final_model,
                embedding_api_key=final_api_key,
                embedding_base_url=final_api_base,
                qdrant_host=getattr(settings, 'QDRANT_HOST', 'localhost'),
                qdrant_port=getattr(settings, 'QDRANT_PORT', 6333),
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                chunk_strategy=chunk_strategy,
                cleaning_preset=cleaning_preset,
                cleaning_config=cleaning_config,
                batch_size=batch_size
            )

            # 5. 处理文档
            result = await processor.process_document(
                file_url=doc_obj.file_url,
                storage_type=doc_obj.storage_type,
                dataset_id=doc_obj.dataset_id,
                document_id=document_id
            )

            # 6. 更新文档状态
            if result['success']:
                # 存储分段信息到数据库
                from apps.rag.models.chunk import DocumentChunk
                
                chunks_to_create = []
                for idx, (chunk, vector_id) in enumerate(zip(result['chunks'], result['vector_ids'])):
                    chunk_obj = DocumentChunk(
                        document_id=document_id,
                        dataset_id=doc_obj.dataset_id,
                        content=chunk['content'],
                        word_count=chunk['word_count'],
                        position=chunk['position'],
                        meta_info=chunk['metadata'],
                        vector_id=vector_id
                    )
                    chunks_to_create.append(chunk_obj)
                
                # 批量插入
                db.add_all(chunks_to_create)
                
                # 更新文档状态
                await doc_dal.update_indexing_status(
                    document_id,
                    status="indexed",
                    word_count=result['word_count'],
                    chunk_count=result['chunk_count']
                )
                
                # 更新知识库统计
                await dataset_dal.update_document_count(doc_obj.dataset_id)
                
                await db.commit()
                
                logger.info(f"文档索引成功: {document_id}, 分段数: {result['chunk_count']}")
                return {
                    'success': True,
                    'document_id': document_id,
                    'word_count': result['word_count'],
                    'chunk_count': result['chunk_count']
                }
            else:
                # 索引失败
                await doc_dal.update_indexing_status(
                    document_id,
                    status="error",
                    error=result['error']
                )
                await db.commit()
                
                logger.error(f"文档索引失败: {document_id}, 错误: {result['error']}")
                return {
                    'success': False,
                    'document_id': document_id,
                    'error': result['error']
                }

        except Exception as e:
            logger.error(f"文档索引异常: {document_id}, {str(e)}")
            
            # 更新为错误状态
            try:
                doc_dal = DocumentDal(db)
                await doc_dal.update_indexing_status(
                    document_id,
                    status="error",
                    error=str(e)
                )
                await db.commit()
            except Exception:
                pass
            
            return {
                'success': False,
                'document_id': document_id,
                'error': str(e)
            }


@celery_app.task(name='apps.rag.tasks.indexing.batch_index_documents')
def batch_index_documents_task(document_ids: list[int], embedding_provider: str = None, embedding_api_key: str = None):
    """
    批量索引文档

    Args:
        document_ids: 文档 ID 列表
        embedding_provider: Embedding 提供商
        embedding_api_key: API 密钥
    """
    results = []
    for doc_id in document_ids:
        # 触发单个文档索引任务
        task_result = index_document_task.delay(
            document_id=doc_id,
            embedding_provider=embedding_provider,
            embedding_api_key=embedding_api_key
        )
        results.append({
            'document_id': doc_id,
            'task_id': task_result.id
        })
    
    return {
        'total': len(document_ids),
        'results': results
    }


@celery_app.task(name='apps.rag.tasks.indexing.reindex_dataset')
def reindex_dataset_task(dataset_id: int):
    """
    重建知识库索引

    Args:
        dataset_id: 知识库 ID
    """
    import asyncio
    
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        # 如果没有事件循环，创建一个新的
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(_reindex_dataset_async(dataset_id))


async def _reindex_dataset_async(dataset_id: int):
    """
    重建知识库索引（异步）
    """
    from apps.rag.crud.document import DocumentDal
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    
    # 创建数据库会话
    engine = create_async_engine(
        settings.SQLALCHEMY_DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        pool_recycle=3600
    )
    session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with session_factory() as db:
        try:
            # 获取知识库的所有文档
            doc_dal = DocumentDal(db)
            documents = await doc_dal.get_datas(
                dataset_id=dataset_id,
                v_return_count=False,
                v_schema=None
            )
            
            # 触发批量索引
            document_ids = [doc.id for doc in documents]
            if document_ids:
                # 获取知识库的 embedding 配置
                from apps.rag.crud.dataset import DatasetDal
                dataset_dal = DatasetDal(db)
                dataset_obj = await dataset_dal.get_data(dataset_id, v_schema=None, v_return_none=True)
                
                embedding_provider = dataset_obj.embedding_model_provider if dataset_obj else None
                embedding_api_key = getattr(settings, 'OPENAI_API_KEY', None)
                
                batch_index_documents_task.delay(
                    document_ids=document_ids,
                    embedding_provider=embedding_provider,
                    embedding_api_key=embedding_api_key
                )
            
            logger.info(f"知识库 {dataset_id} 的 {len(document_ids)} 个文档已加入索引队列")
            
            return {
                'success': True,
                'dataset_id': dataset_id,
                'document_count': len(document_ids)
            }
        
        except Exception as e:
            logger.error(f"重建索引失败: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
        finally:
            await engine.dispose()

