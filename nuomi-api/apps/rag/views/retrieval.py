#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/12
# @File           : retrieval.py
# @IDE            : PyCharm
# @desc           : RAG 检索 API

from fastapi import APIRouter, Depends
from typing import List, Optional
from pydantic import BaseModel, Field
from utils.response import SuccessResponse, ErrorResponse
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from apps.rag.services.retrieval_service import RetrievalService
from application import settings

app = APIRouter()


class RetrievalRequest(BaseModel):
    """检索请求"""
    dataset_ids: List[int] = Field(..., description="知识库 ID 列表")
    query: str = Field(..., min_length=1, max_length=2000, description="查询文本")
    top_k: int = Field(default=4, ge=1, le=20, description="返回结果数量")
    score_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="相似度阈值")


class AppRetrievalRequest(BaseModel):
    """应用检索请求"""
    app_id: int = Field(..., description="应用 ID")
    query: str = Field(..., min_length=1, max_length=2000, description="查询文本")
    top_k: int = Field(default=4, ge=1, le=20, description="返回结果数量")
    score_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="相似度阈值")


@app.post("/retrieval/search", summary="检索相关文档")
async def search_documents(
    request: RetrievalRequest,
    auth: Auth = Depends(AllUserAuth())
):
    """
    从指定知识库检索相关文档
    
    Args:
        request: 检索请求
        auth: 认证信息
    
    Returns:
        检索结果列表
    """
    try:
        # 创建检索服务
        retrieval_service = RetrievalService(auth.db)
        
        # 执行检索
        results = await retrieval_service.retrieve(
            dataset_ids=request.dataset_ids,
            query=request.query,
            top_k=request.top_k,
            score_threshold=request.score_threshold,
            embedding_provider=getattr(settings, 'EMBEDDING_PROVIDER', 'openai'),
            embedding_api_key=getattr(settings, 'OPENAI_API_KEY', None),
            embedding_base_url=getattr(settings, 'OPENAI_BASE_URL', None),
            qdrant_host=getattr(settings, 'QDRANT_HOST', 'localhost'),
            qdrant_port=getattr(settings, 'QDRANT_PORT', 6333)
        )
        
        # 格式化上下文
        context = retrieval_service.format_retrieval_context(results)
        
        return SuccessResponse({
            'results': results,
            'context': context,
            'count': len(results)
        })
    
    except Exception as e:
        return ErrorResponse(f"检索失败: {str(e)}")


@app.post("/retrieval/search-by-app", summary="根据应用检索文档")
async def search_documents_by_app(
    request: AppRetrievalRequest,
    auth: Auth = Depends(AllUserAuth())
):
    """
    根据应用配置的知识库检索相关文档
    
    Args:
        request: 应用检索请求
        auth: 认证信息
    
    Returns:
        检索结果列表
    """
    try:
        # 创建检索服务
        retrieval_service = RetrievalService(auth.db)
        
        # 执行检索
        results = await retrieval_service.retrieve_from_app(
            app_id=request.app_id,
            query=request.query,
            top_k=request.top_k,
            score_threshold=request.score_threshold,
            embedding_provider=getattr(settings, 'EMBEDDING_PROVIDER', 'openai'),
            embedding_api_key=getattr(settings, 'OPENAI_API_KEY', None),
            embedding_base_url=getattr(settings, 'OPENAI_BASE_URL', None),
            qdrant_host=getattr(settings, 'QDRANT_HOST', 'localhost'),
            qdrant_port=getattr(settings, 'QDRANT_PORT', 6333)
        )
        
        # 格式化上下文
        context = retrieval_service.format_retrieval_context(results)
        
        return SuccessResponse({
            'results': results,
            'context': context,
            'count': len(results)
        })
    
    except Exception as e:
        return ErrorResponse(f"检索失败: {str(e)}")


@app.get("/retrieval/test/{dataset_id}", summary="测试检索功能")
async def test_retrieval(
    dataset_id: int,
    query: str,
    top_k: int = 4,
    auth: Auth = Depends(AllUserAuth())
):
    """
    测试检索功能（开发用）
    
    Args:
        dataset_id: 知识库 ID
        query: 查询文本
        top_k: 返回结果数量
        auth: 认证信息
    
    Returns:
        检索结果
    """
    try:
        retrieval_service = RetrievalService(auth.db)
        
        results = await retrieval_service.retrieve(
            dataset_ids=[dataset_id],
            query=query,
            top_k=top_k,
            score_threshold=0.5,
            embedding_provider=getattr(settings, 'EMBEDDING_PROVIDER', 'openai'),
            embedding_api_key=getattr(settings, 'OPENAI_API_KEY', None),
            embedding_base_url=getattr(settings, 'OPENAI_BASE_URL', None),
            qdrant_host=getattr(settings, 'QDRANT_HOST', 'localhost'),
            qdrant_port=getattr(settings, 'QDRANT_PORT', 6333)
        )
        
        context = retrieval_service.format_retrieval_context(results)
        
        return SuccessResponse({
            'query': query,
            'dataset_id': dataset_id,
            'results': results,
            'context': context,
            'count': len(results)
        })
    
    except Exception as e:
        return ErrorResponse(f"检索失败: {str(e)}")










