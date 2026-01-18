#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : rag_config.py
# @IDE            : PyCharm
# @desc           : RAG配置API路由（简化版，可构建）

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, Body

from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from utils.response import SuccessResponse, ErrorResponse

router = APIRouter(prefix="/rag", tags=["RAG配置"])


###########################################################
#    Embedding配置接口
###########################################################

@router.get("/embedding/providers", summary="获取可用的Embedding提供商")
async def get_embedding_providers():
    """获取所有可用的Embedding提供商列表"""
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
            "value": "dashscope",
            "label": "阿里通义",
            "description": "阿里云通义千问 (国内)",
            "requires_api_key": True,
            "default_model": "text-embedding-v2"
        }
    ]
    return SuccessResponse(data=providers)


@router.get("/embedding/models/{provider}", summary="获取提供商的可用模型")
async def get_embedding_models(provider: str):
    """获取指定提供商的可用模型列表"""
    try:
        # 延迟导入
        from apps.rag.services.langchain_embedding import ConfigurableEmbeddingFactory
        models = ConfigurableEmbeddingFactory.get_available_models(provider)
        return SuccessResponse(data=models)
    except ImportError:
        return ErrorResponse(msg="LangChain依赖未安装")
    except Exception as e:
        return ErrorResponse(msg=f"获取模型列表失败: {str(e)}")


@router.get("/embedding/presets", summary="获取Embedding预设配置")
async def get_embedding_presets():
    """获取推荐的Embedding预设配置"""
    presets = {
        "high_quality": {
            "provider": "openai",
            "model": "text-embedding-3-large",
            "dimension": 3072,
            "description": "最高质量，适合精度要求高的场景"
        },
        "balanced": {
            "provider": "openai",
            "model": "text-embedding-3-small",
            "dimension": 1536,
            "description": "性价比最佳，推荐大多数场景"
        }
    }
    return SuccessResponse(data=presets)


@router.post("/embedding/test", summary="测试Embedding配置")
async def test_embedding_config(
    config: Dict[str, Any] = Body(..., description="Embedding配置")
):
    """测试Embedding配置是否可用"""
    try:
        # 延迟导入
        from apps.rag.services.langchain_embedding import ConfigurableEmbeddingFactory
        result = await ConfigurableEmbeddingFactory.test_connection(
            provider=config.get("provider"),
            model=config.get("model"),
            api_key=config.get("api_key"),
            api_base=config.get("api_base")
        )
        return SuccessResponse(data=result)
    except ImportError:
        return ErrorResponse(msg="LangChain依赖未安装")
    except Exception as e:
        return ErrorResponse(msg=f"测试失败: {str(e)}")


###########################################################
#    分块配置接口
###########################################################

@router.get("/chunk/strategies", summary="获取可用的分块策略")
async def get_chunk_strategies():
    """获取所有可用的分块策略"""
    strategies = [
        {
            "value": "recursive",
            "label": "递归分块",
            "description": "智能递归分块，推荐大多数场景",
            "recommended": True
        },
        {
            "value": "semantic",
            "label": "语义分块",
            "description": "基于语义相似度分块，保持语义完整性"
        },
        {
            "value": "markdown",
            "label": "Markdown分块",
            "description": "针对Markdown格式优化，保持文档结构"
        }
    ]
    return SuccessResponse(data=strategies)


@router.get("/chunk/cleaning-presets", summary="获取可用的清洗预设")
async def get_cleaning_presets():
    """获取所有可用的文本清洗预设"""
    presets = [
        {
            "value": "minimal",
            "label": "最小清洗",
            "description": "仅移除HTML标签和多余空白",
            "options": {
                "remove_extra_whitespace": True,
                "remove_html_tags": True,
                "normalize_unicode": True
            }
        },
        {
            "value": "standard",
            "label": "标准清洗",
            "description": "移除URL、短行，适合大多数场景",
            "recommended": True,
            "options": {
                "remove_extra_whitespace": True,
                "remove_html_tags": True,
                "normalize_unicode": True,
                "remove_urls": True,
                "min_line_length": 5
            }
        },
        {
            "value": "aggressive",
            "label": "深度清洗",
            "description": "移除邮箱、电话等敏感信息",
            "options": {
                "remove_extra_whitespace": True,
                "remove_html_tags": True,
                "normalize_unicode": True,
                "remove_urls": True,
                "remove_emails": True,
                "remove_phone_numbers": True,
                "min_line_length": 10
            }
        }
    ]
    return SuccessResponse(data=presets)


###########################################################
#    检索配置接口
###########################################################

@router.get("/retrieval/strategies", summary="获取可用的检索策略")
async def get_retrieval_strategies():
    """获取所有可用的检索策略"""
    strategies = [
        {
            "value": "vector",
            "label": "向量检索",
            "description": "基于向量相似度检索，速度快",
            "recommended": True
        },
        {
            "value": "hybrid",
            "label": "混合检索",
            "description": "向量检索 + BM25关键词检索，召回率高"
        },
        {
            "value": "multi_query",
            "label": "多查询检索",
            "description": "生成多个查询变体，提升召回率"
        }
    ]
    return SuccessResponse(data=strategies)


@router.get("/retrieval/rerank-models", summary="获取可用的重排序模型")
async def get_rerank_models():
    """获取所有可用的重排序模型"""
    models = [
        {
            "value": "bge-reranker-base",
            "label": "BGE Reranker Base",
            "description": "BAAI 基础重排序模型，速度快"
        },
        {
            "value": "bge-reranker-large",
            "label": "BGE Reranker Large",
            "description": "BAAI 大型重排序模型，效果更好",
            "recommended": True
        },
        {
            "value": "bge-reranker-v2-m3",
            "label": "BGE Reranker v2 M3",
            "description": "BAAI 多语言重排序模型"
        }
    ]
    return SuccessResponse(data=models)


@router.get("/retrieval/presets", summary="获取检索预设配置")
async def get_retrieval_presets():
    """获取推荐的检索预设配置"""
    presets = {
        "fast": {
            "strategy": "vector",
            "search_kwargs": {"k": 4},
            "description": "快速检索，适合实时场景"
        },
        "balanced": {
            "strategy": "hybrid",
            "search_kwargs": {"k": 6},
            "description": "平衡检索，推荐大多数场景"
        }
    }
    return SuccessResponse(data=presets)


###########################################################
#    知识库配置接口
###########################################################

@router.put("/datasets/{dataset_id}/embedding-config", summary="更新知识库Embedding配置")
async def update_dataset_embedding_config(
    dataset_id: int,
    config: Dict[str, Any] = Body(..., description="Embedding配置"),
    auth: Auth = Depends(AllUserAuth())
):
    """更新知识库的Embedding配置"""
    from apps.rag.crud.dataset import DatasetDal
    
    try:
        dal = DatasetDal(auth.db)
        dataset = await dal.get_data(dataset_id, v_schema=None, v_return_none=True)
        if not dataset:
            return ErrorResponse(msg="知识库不存在")
        
        await dal.update_data(dataset_id, {"embedding_config": config})
        return SuccessResponse(msg="Embedding配置已更新")
    except Exception as e:
        return ErrorResponse(msg=f"更新失败: {str(e)}")


@router.put("/datasets/{dataset_id}/chunk-config", summary="更新知识库分块配置")
async def update_dataset_chunk_config(
    dataset_id: int,
    config: Dict[str, Any] = Body(..., description="分块配置"),
    auth: Auth = Depends(AllUserAuth())
):
    """更新知识库的分块配置"""
    from apps.rag.crud.dataset import DatasetDal
    
    try:
        dal = DatasetDal(auth.db)
        dataset = await dal.get_data(dataset_id, v_schema=None, v_return_none=True)
        if not dataset:
            return ErrorResponse(msg="知识库不存在")
        
        await dal.update_data(dataset_id, {"chunk_config": config})
        return SuccessResponse(msg="分块配置已更新")
    except Exception as e:
        return ErrorResponse(msg=f"更新失败: {str(e)}")


@router.put("/datasets/{dataset_id}/retrieval-config", summary="更新知识库检索配置")
async def update_dataset_retrieval_config(
    dataset_id: int,
    config: Dict[str, Any] = Body(..., description="检索配置"),
    auth: Auth = Depends(AllUserAuth())
):
    """更新知识库的检索配置"""
    from apps.rag.crud.dataset import DatasetDal
    
    try:
        dal = DatasetDal(auth.db)
        dataset = await dal.get_data(dataset_id, v_schema=None, v_return_none=True)
        if not dataset:
            return ErrorResponse(msg="知识库不存在")
        
        await dal.update_data(dataset_id, {"retrieval_config": config})
        return SuccessResponse(msg="检索配置已更新")
    except Exception as e:
        return ErrorResponse(msg=f"更新失败: {str(e)}")


@router.get("/datasets/{dataset_id}/config", summary="获取知识库完整配置")
async def get_dataset_config(
    dataset_id: int,
    auth: Auth = Depends(AllUserAuth())
):
    """获取知识库的完整RAG配置"""
    from apps.rag.crud.dataset import DatasetDal
    
    try:
        dal = DatasetDal(auth.db)
        dataset = await dal.get_data(dataset_id, v_schema=None, v_return_none=True)
        if not dataset:
            return ErrorResponse(msg="知识库不存在")
        
        return SuccessResponse(data={
            "embedding_config": dataset.embedding_config or {},
            "chunk_config": dataset.chunk_config or {},
            "retrieval_config": dataset.retrieval_config or {}
        })
    except Exception as e:
        return ErrorResponse(msg=f"获取配置失败: {str(e)}")


@router.post("/datasets/{dataset_id}/search", summary="搜索知识库文档")
async def search_dataset_documents(
    dataset_id: int,
    query: str = Body(..., embed=True, description="查询文本"),
    k: int = Body(4, embed=True, description="返回结果数量"),
    score_threshold: float = Body(0.5, embed=True, description="相似度阈值"),
    auth: Auth = Depends(AllUserAuth())
):
    """搜索知识库中的相关文档"""
    from apps.rag.services.retrieval_service import RetrievalService
    from application import settings
    
    try:
        retrieval_service = RetrievalService(auth.db)
        results = await retrieval_service.retrieve(
            dataset_ids=[dataset_id],
            query=query,
            top_k=k,
            score_threshold=score_threshold,
            qdrant_host=getattr(settings, 'QDRANT_HOST', 'localhost'),
            qdrant_port=getattr(settings, 'QDRANT_PORT', 6333)
        )
        
        # 格式化结果
        formatted_results = []
        for result in results:
            formatted_results.append({
                "content": result.get("payload", {}).get("content", ""),
                "score": round(result.get("score", 0), 4),
                "document_name": result.get("document_name", "未知文档"),
                "document_id": result.get("payload", {}).get("document_id"),
                "position": result.get("payload", {}).get("position", 0)
            })
        
        return SuccessResponse(data=formatted_results)
    except Exception as e:
        return ErrorResponse(msg=f"搜索失败: {str(e)}")
