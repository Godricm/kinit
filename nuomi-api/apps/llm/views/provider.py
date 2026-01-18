#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/07
# @File           : provider.py
# @IDE            : PyCharm
# @desc           : 模型提供商 API 接口

from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import joinedload
from utils.response import SuccessResponse, ErrorResponse
from core.dependencies import IdList
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from core.model_runtime.client_factory import LLMClientFactory
from .. import schemas, crud, models
from ..params import ProviderParams
from ..services.provider_test import ProviderConnectionTester
from ..utils.encryption import get_encrypter
from .model import app as model_app

app = APIRouter()

# 包含统一模型管理路由
app.include_router(model_app)


###########################################################
#    提供商类型和配置信息
###########################################################
@app.get("/providers/supported", summary="获取所有支持的提供商类型")
async def get_supported_providers(
        auth: Auth = Depends(AllUserAuth())
):
    """
    获取系统支持的所有提供商类型信息
    
    包含：
    - 提供商名称和描述
    - 默认Base URL
    - 是否兼容OpenAI格式
    """
    providers_info = LLMClientFactory.get_all_providers()
    return SuccessResponse(providers_info)


###########################################################
#    模型提供商管理
###########################################################
@app.get("/providers", summary="获取提供商列表")
async def get_providers(
        params: ProviderParams = Depends(),
        auth: Auth = Depends(AllUserAuth())
):
    """获取提供商列表（不包含敏感配置信息）"""
    datas, count = await crud.ProviderDal(auth.db).get_datas(
        **params.dict(),
        v_return_count=True
    )
    return SuccessResponse(datas, count=count)


@app.post("/providers", summary="创建提供商")
async def create_provider(
        data: schemas.LLMProviderIn,
        auth: Auth = Depends(AllUserAuth())
):
    """创建新的模型提供商"""
    result = await crud.ProviderDal(auth.db).create_data(
        data=data,
        created_by=auth.user.id
    )
    return SuccessResponse(result)


@app.get("/providers/{data_id}", summary="获取提供商详情")
async def get_provider(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """获取提供商详情（包含配置信息）"""
    result = await crud.ProviderDal(auth.db).get_data_with_config(data_id)
    return SuccessResponse(result)


@app.put("/providers/{data_id}", summary="更新提供商")
async def update_provider(
        data_id: int,
        data: schemas.LLMProviderUpdate,
        auth: Auth = Depends(AllUserAuth())
):
    """更新提供商信息"""
    result = await crud.ProviderDal(auth.db).put_data(data_id, data)
    return SuccessResponse(result)


@app.delete("/providers", summary="批量删除提供商")
async def delete_providers(
        ids: IdList,
        auth: Auth = Depends(AllUserAuth())
):
    """批量删除提供商（软删除）"""
    await crud.ProviderDal(auth.db).delete_datas(ids=ids.ids, v_soft=True)
    return SuccessResponse("删除成功")


@app.post("/providers/{data_id}/test", summary="测试提供商连接")
async def test_provider_connection(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """
    测试提供商连接
    
    测试成功后，如果提供商状态为无效，会自动设置为有效
    测试成功后会自动同步模型列表
    """
    # 获取提供商信息
    provider_obj = await crud.ProviderDal(auth.db).get_data(data_id)
    
    # 解密配置
    encrypter = get_encrypter()
    config_dict = {}
    if provider_obj.config_encrypted:
        try:
            config_dict = encrypter.decrypt_config(provider_obj.config_encrypted)
        except Exception as e:
            return ErrorResponse(f"配置解密失败: {str(e)}")
    
    config = schemas.ProviderConfig(**config_dict)
    
    # 执行连接测试
    try:
        test_result = await ProviderConnectionTester.test_provider(
            provider_type=provider_obj.type,
            config=config
        )
        
        # 如果测试成功且当前状态为无效，自动设置为有效
        if test_result.get("success"):
            if not provider_obj.is_valid:
                provider_obj.is_valid = True
                await auth.db.flush()
            
            # 测试成功后，自动同步模型列表
            try:
                models_data = await ProviderConnectionTester.fetch_provider_models(
                    provider_type=provider_obj.type,
                    config=config
                )
                await crud.ModelDal(auth.db).sync_models_from_api(
                    provider_id=data_id,
                    models_data=models_data,
                    provider_type=provider_obj.type
                )
            except Exception as e:
                # 模型同步失败不影响测试结果，记录日志即可
                pass
        
        return SuccessResponse(test_result)
    
    except Exception as e:
        # 测试失败，确保状态为无效
        if provider_obj.is_valid:
            provider_obj.is_valid = False
            await auth.db.flush()
        
        return ErrorResponse(str(e))


@app.post("/providers/test", summary="测试提供商配置（不保存）")
async def test_provider_config(
        data: dict = Body(..., description="测试数据：{provider_type: str, config: ProviderConfig}"),
        auth: Auth = Depends(AllUserAuth())
):
    """
    测试提供商配置（不保存到数据库）
    
    用于在创建或更新提供商前测试配置是否正确
    
    请求体格式:
    {
        "provider_type": "openai",
        "config": {
            "api_key": "...",
            "base_url": "..."
        }
    }
    """
    try:
        provider_type = data.get("provider_type")
        config_dict = data.get("config", {})
        
        if not provider_type:
            return ErrorResponse("provider_type 不能为空")
        
        config = schemas.ProviderConfig(**config_dict)
        
        test_result = await ProviderConnectionTester.test_provider(
            provider_type=provider_type,
            config=config
        )
        return SuccessResponse(test_result)
    except Exception as e:
        return ErrorResponse(str(e))


###########################################################
#    模型管理
###########################################################
@app.get("/providers/{data_id}/models", summary="获取提供商模型列表")
async def get_provider_models(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """获取指定提供商的所有模型"""
    models_list = await crud.ModelDal(auth.db).get_models_by_provider(data_id)
    return SuccessResponse(models_list)


@app.post("/providers/{data_id}/models", summary="手动创建模型")
async def create_provider_model(
        data_id: int,
        data: schemas.LLMModelIn = Body(...),
        auth: Auth = Depends(AllUserAuth())
):
    """手动为提供商创建模型"""
    # 确保 provider_id 匹配
    if data.provider_id != data_id:
        return ErrorResponse("provider_id 不匹配")
    
    # 检查是否已存在相同的 model_id
    existing_models = await crud.ModelDal(auth.db).get_models_by_provider(data_id)
    for model in existing_models:
        if model.get("model_id") == data.model_id:
            return ErrorResponse(f"模型 ID '{data.model_id}' 已存在")
    
    # 创建模型
    result = await crud.ModelDal(auth.db).create_data(data=data)
    return SuccessResponse(result, message="模型创建成功")


@app.post("/providers/{data_id}/models/sync", summary="同步提供商模型列表")
async def sync_provider_models(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """
    从提供商 API 同步模型列表

    支持自动同步（从 API 获取）和手动同步（使用预定义列表）
    """
    # 获取提供商信息
    provider_obj = await crud.ProviderDal(auth.db).get_data(data_id)

    # 解密配置
    encrypter = get_encrypter()
    config_dict = {}
    if provider_obj.config_encrypted:
        try:
            config_dict = encrypter.decrypt_config(provider_obj.config_encrypted)
        except Exception as e:
            return ErrorResponse(f"配置解密失败: {str(e)}")

    config = schemas.ProviderConfig(**config_dict)

    # 获取模型列表
    try:
        models_data = await ProviderConnectionTester.fetch_provider_models(
            provider_type=provider_obj.type,
            config=config
        )

        # 同步到数据库
        result = await crud.ModelDal(auth.db).sync_models_from_api(
            provider_id=data_id,
            models_data=models_data,
            provider_type=provider_obj.type
        )

        return SuccessResponse(result, message="模型列表同步成功")

    except Exception as e:
        return ErrorResponse(f"同步失败: {str(e)}")

