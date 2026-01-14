#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : rag_config.py
# @IDE            : PyCharm
# @desc           : RAG配置API路由

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, Body
from sqlalchemy.ext.asyncio import AsyncSession

from core.dependencies import AllUserAuth
from db.db_base import get_db
from utils.response import SuccessResponse, ErrorResponse
from apps.rag.services.langchain_embedding import ConfigurableEmbeddingFactory, EmbeddingConfig
from apps.rag.services.langchain_chunking import ChunkStrategy
from apps.rag.services.langchain_retriever import RetrieverStrategy, RetrievalConfig
from apps.rag.services.rag_service import RAGIntegrationService
from apps.rag.models import Dataset
from sqlalchemy import select, update

router = APIRouter(prefix="/rag", tags=["RAG配置"])


@router.get("/embedding/providers", summary="获取可用的Embedding提供商")
async def get_embedding_providers():
    """
    获取所有可用的Embedding提供商列表
    
    Returns:
        List[Dict]: 提供商列表
    """
    providers = [
        {
            "value": "openai",
            "label": "OpenAI",
            "description": "OpenAI Embeddings (推荐)",
            "requires_api_key": True,
            "default_model": "text-embedding-3-small"
        },
        {
            "value": "huggingface",
            "label": "HuggingFace",
            "description": "本地模型 (免费)",
            "requires_api_key": False,
            "default_model": "BAAI/bge-m3"
        },
        {
            "value": "cohere",
            "label": "Cohere",
            "description": "Cohere Embeddings",
            "requires_api_key": True,
            "default_model": "embed-multilingual-v3.0"
        },
        {
            "value": "dashscope",
            "label": "阿里通义",
            "description": "阿里云通义千问 (国内)",
            "requires_api_key": True,
            "default_model": "text-embedding-v2"
        },
        {
            "value": "qianfan",
            "label": "百度文心",
            "description": "百度文心一言 (国内)",
            "requires_api_key": True,
            "default_model": "embedding-v1"
        }
    ]
    return SuccessResponse(data=providers)


@router.get("/embedding/models/{provider}", summary="获取提供商的可用模型")
async def get_embedding_models(provider: str):
    """
    获取指定提供商的可用模型列表
    
    Args:
        provider: 提供商名称
    """
    try:
        models = ConfigurableEmbeddingFactory.get_available_models(provider)
        return SuccessResponse(data=models)
    except Exception as e:
        return ErrorResponse(msg=f"获取模型列表失败: {str(e)}")


@router.get("/embedding/presets", summary="获取Embedding预设配置")
async def get_embedding_presets():
    """获取推荐的Embedding预设配置"""
    return SuccessResponse(data=EmbeddingConfig.PRESETS)


@router.post("/embedding/test", summary="测试Embedding配置")
async def test_embedding_config(
    config: Dict[str, Any] = Body(..., description="Embedding配置")
):
    """
    测试Embedding配置是否可用
    
    Args:
        config: {
            "provider": str,
            "model": str,
            "api_key": str (可选),
            ...
        }
    """
    try:
        result = await ConfigurableEmbeddingFactory.test_connection(
            provider=config.get("provider"),
            model=config.get("model"),
            api_key=config.get("api_key"),
            api_base=config.get("api_base")
        )
        return SuccessResponse(data=result)
    except Exception as e:
        return ErrorResponse(msg=f"测试失败: {str(e)}")


@router.get("/chunk/strategies", summary="获取可用的分块策略")
async def get_chunk_strategies():
    """获取所有可用的分块策略"""
    strategies = [
        {
            "value": ChunkStrategy.RECURSIVE,
            "label": "递归分块",
            "description": "智能递归分块，推荐大多数场景",
            "suitable_for": ["通用文本", "文章", "文档"],
            "recommended": True
        },
        {
            "value": ChunkStrategy.SEMANTIC,
            "label": "语义分块",
            "description": "基于语义相似度分块，质量最高",
            "suitable_for": ["长文本", "论文", "报告"],
            "requires_embedding": True
        },
        {
            "value": ChunkStrategy.MARKDOWN,
            "label": "Markdown分块",
            "description": "针对Markdown格式优化",
            "suitable_for": ["Markdown文档"],
        },
        {
            "value": ChunkStrategy.CODE_PYTHON,
            "label": "Python代码分块",
            "description": "针对Python代码优化",
            "suitable_for": ["Python代码"],
        },
        {
            "value": ChunkStrategy.HTML,
            "label": "HTML分块",
            "description": "针对HTML格式优化",
            "suitable_for": ["HTML网页"],
        },
    ]
    return SuccessResponse(data=strategies)


@router.get("/retrieval/strategies", summary="获取可用的检索策略")
async def get_retrieval_strategies():
    """获取所有可用的检索策略"""
    strategies = [
        {
            "value": RetrieverStrategy.VECTOR,
            "label": "向量检索",
            "description": "基于向量相似度检索，速度快",
            "suitable_for": ["实时场景", "快速检索"],
            "recommended": False
        },
        {
            "value": RetrieverStrategy.HYBRID,
            "label": "混合检索",
            "description": "向量检索 + 关键词检索，召回率高",
            "suitable_for": ["大多数场景"],
            "recommended": True
        },
        {
            "value": RetrieverStrategy.CONTEXTUAL_COMPRESSION,
            "label": "上下文压缩检索",
            "description": "过滤冗余信息，提高结果质量",
            "suitable_for": ["高质量场景"],
            "recommended": False
        },
        {
            "value": RetrieverStrategy.MULTI_QUERY,
            "label": "多查询检索",
            "description": "生成多个查询视角，提高召回率",
            "suitable_for": ["复杂查询"],
            "requires_llm": True
        }
    ]
    return SuccessResponse(data=strategies)


@router.get("/retrieval/presets", summary="获取检索预设配置")
async def get_retrieval_presets():
    """获取推荐的检索预设配置"""
    return SuccessResponse(data=RetrievalConfig.PRESETS)


@router.put("/datasets/{dataset_id}/embedding-config", summary="更新知识库Embedding配置")
async def update_dataset_embedding_config(
    dataset_id: int,
    config: Dict[str, Any] = Body(..., description="Embedding配置"),
    db: AsyncSession = Depends(get_db),
    auth=Depends(AllUserAuth())
):
    """
    更新知识库的Embedding配置
    
    Args:
        dataset_id: 知识库ID
        config: Embedding配置
    """
    try:
        # 验证知识库是否存在
        result = await db.execute(
            select(Dataset).where(Dataset.id == dataset_id)
        )
        dataset = result.scalar_one_or_none()
        if not dataset:
            return ErrorResponse(msg="知识库不存在")
        
        # 更新配置
        await db.execute(
            update(Dataset)
            .where(Dataset.id == dataset_id)
            .values(embedding_config=config)
        )
        await db.commit()
        
        return SuccessResponse(msg="Embedding配置更新成功")
    except Exception as e:
        await db.rollback()
        return ErrorResponse(msg=f"更新失败: {str(e)}")


@router.put("/datasets/{dataset_id}/chunk-config", summary="更新知识库分块配置")
async def update_dataset_chunk_config(
    dataset_id: int,
    config: Dict[str, Any] = Body(..., description="分块配置"),
    db: AsyncSession = Depends(get_db),
    auth=Depends(AllUserAuth())
):
    """更新知识库的分块配置"""
    try:
        result = await db.execute(
            select(Dataset).where(Dataset.id == dataset_id)
        )
        dataset = result.scalar_one_or_none()
        if not dataset:
            return ErrorResponse(msg="知识库不存在")
        
        await db.execute(
            update(Dataset)
            .where(Dataset.id == dataset_id)
            .values(chunk_config=config)
        )
        await db.commit()
        
        return SuccessResponse(msg="分块配置更新成功")
    except Exception as e:
        await db.rollback()
        return ErrorResponse(msg=f"更新失败: {str(e)}")


@router.put("/datasets/{dataset_id}/retrieval-config", summary="更新知识库检索配置")
async def update_dataset_retrieval_config(
    dataset_id: int,
    config: Dict[str, Any] = Body(..., description="检索配置"),
    db: AsyncSession = Depends(get_db),
    auth=Depends(AllUserAuth())
):
    """更新知识库的检索配置"""
    try:
        result = await db.execute(
            select(Dataset).where(Dataset.id == dataset_id)
        )
        dataset = result.scalar_one_or_none()
        if not dataset:
            return ErrorResponse(msg="知识库不存在")
        
        await db.execute(
            update(Dataset)
            .where(Dataset.id == dataset_id)
            .values(retrieval_config=config)
        )
        await db.commit()
        
        return SuccessResponse(msg="检索配置更新成功")
    except Exception as e:
        await db.rollback()
        return ErrorResponse(msg=f"更新失败: {str(e)}")


@router.get("/datasets/{dataset_id}/config", summary="获取知识库完整配置")
async def get_dataset_config(
    dataset_id: int,
    db: AsyncSession = Depends(get_db),
    auth=Depends(AllUserAuth())
):
    """获取知识库的完整RAG配置"""
    try:
        rag_service = RAGIntegrationService(db)
        config = await rag_service.get_dataset_config(dataset_id)
        return SuccessResponse(data=config)
    except Exception as e:
        return ErrorResponse(msg=f"获取配置失败: {str(e)}")


@router.post("/datasets/{dataset_id}/search", summary="搜索知识库文档")
async def search_dataset_documents(
    dataset_id: int,
    query: str = Body(..., embed=True, description="查询文本"),
    k: int = Body(4, embed=True, description="返回结果数量"),
    db: AsyncSession = Depends(get_db),
    auth=Depends(AllUserAuth())
):
    """
    搜索知识库中的相关文档
    
    Args:
        dataset_id: 知识库ID
        query: 查询文本
        k: 返回结果数量
    """
    try:
        rag_service = RAGIntegrationService(db)
        documents = await rag_service.search_documents(
            dataset_id=dataset_id,
            query=query,
            k=k
        )
        return SuccessResponse(data=documents)
    except Exception as e:
        return ErrorResponse(msg=f"搜索失败: {str(e)}")

