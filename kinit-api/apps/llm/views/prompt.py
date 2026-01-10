#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : prompt.py
# @IDE            : PyCharm
# @desc           : 提示词模板 API 接口

from fastapi import APIRouter, Depends
from utils.response import SuccessResponse, ErrorResponse
from core.dependencies import IdList
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from .. import schemas, crud
from ..params import PromptParams
from ..utils.prompt_parser import PromptParser

app = APIRouter()


###########################################################
#    提示词模板管理
###########################################################
@app.get("/prompts", summary="获取提示词模板列表")
async def get_prompts(
        params: PromptParams = Depends(),
        auth: Auth = Depends(AllUserAuth())
):
    """获取提示词模板列表"""
    datas, count = await crud.PromptDal(auth.db).get_datas(
        **params.dict(),
        v_return_count=True
    )
    return SuccessResponse(datas, count=count)


@app.post("/prompts", summary="创建提示词模板")
async def create_prompt(
        data: schemas.PromptTemplateIn,
        auth: Auth = Depends(AllUserAuth())
):
    """创建新的提示词模板"""
    result = await crud.PromptDal(auth.db).create_data(data=data)
    return SuccessResponse(result)


@app.get("/prompts/{data_id}", summary="获取提示词模板详情")
async def get_prompt(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """获取提示词模板详情"""
    result = await crud.PromptDal(auth.db).get_data(data_id, v_schema=schemas.PromptTemplateSimpleOut)
    return SuccessResponse(result)


@app.put("/prompts/{data_id}", summary="更新提示词模板")
async def update_prompt(
        data_id: int,
        data: schemas.PromptTemplateUpdate,
        auth: Auth = Depends(AllUserAuth())
):
    """更新提示词模板信息"""
    result = await crud.PromptDal(auth.db).put_data(data_id, data)
    return SuccessResponse(result)


@app.delete("/prompts", summary="批量删除提示词模板")
async def delete_prompts(
        ids: IdList,
        auth: Auth = Depends(AllUserAuth())
):
    """批量删除提示词模板（软删除）"""
    await crud.PromptDal(auth.db).delete_datas(ids=ids.ids, v_soft=True)
    return SuccessResponse("删除成功")


@app.post("/prompts/test", summary="测试 Prompt 变量解析")
async def test_prompt(
        data: schemas.PromptTestRequest,
        auth: Auth = Depends(AllUserAuth())
):
    """
    测试 Prompt 变量解析和替换
    
    用于在创建或更新模板前测试变量解析是否正确
    """
    try:
        # 提取变量
        variables = PromptParser.extract_variables(data.content)
        
        # 验证变量完整性
        is_valid, missing_vars = PromptParser.validate_variables(
            data.content,
            data.variables
        )
        
        # 替换变量
        rendered_content = PromptParser.replace_variables(
            data.content,
            data.variables
        )
        
        result = schemas.PromptTestResponse(
            rendered_content=rendered_content,
            variables=variables,
            missing_variables=missing_vars
        )
        
        return SuccessResponse(result.model_dump())
    except Exception as e:
        return ErrorResponse(str(e))


@app.post("/prompts/{data_id}/render", summary="渲染提示词模板")
async def render_prompt(
        data_id: int,
        variables: dict,
        auth: Auth = Depends(AllUserAuth())
):
    """
    渲染提示词模板（使用变量替换）
    
    :param data_id: 模板ID
    :param variables: 变量字典
    """
    try:
        template = await crud.PromptDal(auth.db).get_data(data_id)
        
        # 验证变量
        is_valid, missing_vars = PromptParser.validate_variables(
            template.content,
            variables
        )
        
        if not is_valid:
            return ErrorResponse(f"缺少必需的变量: {', '.join(missing_vars)}")
        
        # 渲染内容
        rendered_content = PromptParser.replace_variables(
            template.content,
            variables
        )
        
        return SuccessResponse({
            "rendered_content": rendered_content,
            "template_id": template.id,
            "template_name": template.name
        })
    except Exception as e:
        return ErrorResponse(str(e))

