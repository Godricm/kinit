#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : model.py
# @IDE            : PyCharm
# @desc           : 统一模型管理 API 接口

from enum import Enum
from fastapi import APIRouter, Depends, Query, Body
from sqlalchemy import select, false
from sqlalchemy.orm import joinedload
from sqlalchemy.ext.asyncio import AsyncSession
from utils.response import SuccessResponse, ErrorResponse
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from .. import crud, models, schemas
from ..utils.model_utils import get_category_from_model_type

app = APIRouter()


class ModelType(str, Enum):
    """模型类型枚举"""
    TEXT = "text"           # 文本生成（对话推理）
    EMBEDDING = "embedding" # 向量嵌入
    RERANK = "rerank"      # 重排序
    AUDIO = "audio"        # 音频处理
    VIDEO = "video"        # 视频处理
    IMAGE = "image"        # 图像生成
    SPEECH = "speech"      # 语音识别
    TTS = "tts"            # 文本转语音


@app.get("/models", summary="获取模型列表（统一接口）")
async def get_models(
    model_type: ModelType | None = Query(None, description="模型类型筛选"),
    provider_id: int | None = Query(None, description="提供商ID筛选"),
    category: str | None = Query(None, description="模型分类筛选（从model_type推导）"),
    only_enabled: bool = Query(True, description="仅返回启用的模型"),
    auth: Auth = Depends(AllUserAuth())
):
    """
    统一的模型查询接口
    
    支持多种筛选条件：
    - model_type: 模型类型（text/embedding/rerank等）
    - provider_id: 提供商ID
    - category: 模型分类（可选，会自动从model_type推导）
    - only_enabled: 仅返回启用的模型
    
    注意：category 参数用于筛选，但实际数据中不存储category字段，
    而是从 model_type 自动推导出来。
    """
    # 构建查询条件
    stmt = select(models.LLMModel).options(
        joinedload(models.LLMModel.provider)
    ).where(
        models.LLMModel.is_delete == false()  # 排除已删除的记录
    )
    
    # 应用筛选条件
    if model_type:
        stmt = stmt.where(models.LLMModel.model_type == model_type.value)
    if provider_id:
        stmt = stmt.where(models.LLMModel.provider_id == provider_id)
    if only_enabled:
        stmt = stmt.where(models.LLMModel.is_enabled == True)
    
    # 执行异步查询
    query_result = await auth.db.execute(stmt)
    models_list = query_result.scalars().unique().all()
    
    # 格式化返回数据（category从model_type推导）
    result = []
    for m in models_list:
        model_category = get_category_from_model_type(m.model_type)
        # 如果指定了category筛选，则过滤
        if category and model_category != category:
            continue
        
        result.append({
            "id": m.id,
            "provider_id": m.provider_id,
            "provider_name": m.provider.name,
            "provider_type": m.provider.type,
            "model_id": m.model_id,
            "model_name": m.model_name,
            "model_type": m.model_type,
            "category": model_category,  # 从model_type推导
            "tags": m.tags or [],
            "capabilities": m.capabilities or {},
            "is_enabled": m.is_enabled
        })
    
    return SuccessResponse(result)


@app.put("/models/{model_id}", summary="更新模型信息")
async def update_model(
    model_id: int,
    data: schemas.LLMModelUpdate = Body(...),
    auth: Auth = Depends(AllUserAuth())
):
    """
    更新模型信息
    
    支持更新字段：
    - model_name: 模型名称
    - model_type: 模型类型（text/embedding/rerank等）
    - tags: 能力标签
    - capabilities: 能力配置
    - config: 模型特定配置
    - is_enabled: 是否启用
    """
    # 获取模型
    model_obj = await crud.ModelDal(auth.db).get_data(model_id, v_schema=None, v_return_none=True)
    if not model_obj:
        return ErrorResponse("模型不存在", code=404)
    
    # 更新数据
    result = await crud.ModelDal(auth.db).put_data(model_id, data)
    return SuccessResponse(result, message="模型更新成功")


@app.get("/models/types", summary="获取所有支持的模型类型")
async def get_model_types():
    """返回所有支持的模型类型及其说明（category从model_type自动推导）"""
    model_types_data = [
        {
            "value": "text",
            "label": "文本生成",
            "description": "用于对话、推理、文本生成的LLM模型"
        },
        {
            "value": "embedding",
            "label": "向量嵌入",
            "description": "用于文本向量化的Embedding模型"
        },
        {
            "value": "rerank",
            "label": "重排序",
            "description": "用于检索结果重排序的模型"
        },
        {
            "value": "audio",
            "label": "音频处理",
            "description": "用于音频分析、处理的模型"
        },
        {
            "value": "video",
            "label": "视频处理",
            "description": "用于视频分析、处理的模型"
        },
        {
            "value": "speech",
            "label": "语音识别",
            "description": "用于语音转文字的ASR模型"
        },
        {
            "value": "tts",
            "label": "文本转语音",
            "description": "用于文字转语音的TTS模型"
        },
        {
            "value": "image",
            "label": "图像生成",
            "description": "用于图像生成的模型"
        }
    ]
    
    # 为每个类型添加category（从model_type推导）
    result = [
        {
            **item,
            "category": get_category_from_model_type(item["value"])
        }
        for item in model_types_data
    ]
    
    return SuccessResponse(result)

