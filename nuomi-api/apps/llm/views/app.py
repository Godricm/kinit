#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : app.py
# @IDE            : PyCharm
# @desc           : LLM应用 API 接口

from fastapi import APIRouter, Depends
from utils.response import SuccessResponse, ErrorResponse
from core.dependencies import IdList
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from .. import schemas, crud
from ..params import AppParams

app = APIRouter()


###########################################################
#    LLM应用管理
###########################################################
@app.get("/apps", summary="获取应用列表")
async def get_apps(
        params: AppParams = Depends(),
        auth: Auth = Depends(AllUserAuth())
):
    """获取应用列表"""
    datas, count = await crud.AppDal(auth.db).get_datas(
        **params.dict(),
        v_return_count=True
    )
    return SuccessResponse(datas, count=count)


@app.post("/apps", summary="创建应用")
async def create_app(
        data: schemas.LLMAppIn,
        auth: Auth = Depends(AllUserAuth())
):
    """创建新的LLM应用"""
    result = await crud.AppDal(auth.db).create_data(
        data=data,
        created_by=auth.user.id
    )
    return SuccessResponse(result)


@app.get("/apps/{data_id}", summary="获取应用详情")
async def get_app(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """获取应用详情"""
    result = await crud.AppDal(auth.db).get_data(
        data_id,
        v_schema=schemas.LLMAppOut
    )
    return SuccessResponse(result)


@app.put("/apps/{data_id}", summary="更新应用")
async def update_app(
        data_id: int,
        data: schemas.LLMAppUpdate,
        auth: Auth = Depends(AllUserAuth())
):
    """更新应用信息"""
    result = await crud.AppDal(auth.db).put_data(data_id, data)
    return SuccessResponse(result)


@app.delete("/apps", summary="批量删除应用")
async def delete_apps(
        ids: IdList,
        auth: Auth = Depends(AllUserAuth())
):
    """批量删除应用（软删除）"""
    await crud.AppDal(auth.db).delete_datas(ids=ids.ids, v_soft=True)
    return SuccessResponse("删除成功")


@app.post("/apps/{data_id}/publish", summary="发布应用")
async def publish_app(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """
    发布应用
    
    将应用状态从 draft 改为 published
    """
    result = await crud.AppDal(auth.db).publish_app(data_id)
    return SuccessResponse(result)


@app.post("/apps/{data_id}/archive", summary="归档应用")
async def archive_app(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """
    归档应用
    
    将应用状态改为 archived
    """
    result = await crud.AppDal(auth.db).archive_app(data_id)
    return SuccessResponse(result)

