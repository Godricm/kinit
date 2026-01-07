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
from .. import schemas, crud, models
from ..params import ProviderParams
from ..services.provider_test import ProviderConnectionTester
from ..utils.encryption import get_encrypter

app = APIRouter()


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
        ids: IdList = Depends(),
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
        if test_result.get("success") and not provider_obj.is_valid:
            provider_obj.is_valid = True
            await auth.db.flush()
        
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

