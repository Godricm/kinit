#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow.py
# @IDE            : PyCharm
# @desc           : 工作流管理 API

import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Body, Query
from sqlalchemy.ext.asyncio import AsyncSession

from core.dependencies import IdList
from db.db_base import get_db
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation import Auth
from utils.response import SuccessResponse, ErrorResponse

from apps.workflow.crud import WorkflowDal, WorkflowVersionDal
from apps.workflow.schemas import (
    WorkflowCreate, 
    WorkflowUpdate, 
    WorkflowPublish,
    WorkflowOut,
    WorkflowListOut
)

router = APIRouter()


@router.get("/list", summary="获取工作流列表")
async def get_workflow_list(
    status: Optional[str] = Query(None, description="状态过滤"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取当前用户的工作流列表"""
    dal = WorkflowDal(db)
    
    offset = (page - 1) * limit
    workflows = await dal.get_user_workflows(
        user_id=auth.user.id,
        status=status,
        limit=limit,
        offset=offset
    )
    
    return SuccessResponse(data=[
        WorkflowListOut.model_validate(wf).model_dump()
        for wf in workflows
    ])


@router.post("", summary="创建工作流")
async def create_workflow(
    data: WorkflowCreate,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """创建新工作流"""
    dal = WorkflowDal(db)
    
    workflow = await dal.create_data({
        "uuid": str(uuid.uuid4()),
        "name": data.name,
        "description": data.description,
        "icon": data.icon,
        "draft_graph": data.draft_graph or {"nodes": [], "edges": []},
        "environment_vars": data.environment_vars,
        "features": data.features,
        "status": "draft",
        "current_version": 0,
        "created_by": auth.user.id
    })
    
    return SuccessResponse(data=WorkflowOut.model_validate(workflow).model_dump())


@router.get("/{workflow_id}", summary="获取工作流详情")
async def get_workflow(
    workflow_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工作流详情"""
    dal = WorkflowDal(db)
    
    workflow = await dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权访问此工作流")
    
    return SuccessResponse(data=WorkflowOut.model_validate(workflow).model_dump())


@router.put("/{workflow_id}", summary="更新工作流")
async def update_workflow(
    workflow_id: int,
    data: WorkflowUpdate,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """更新工作流"""
    dal = WorkflowDal(db)
    
    workflow = await dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权修改此工作流")
    
    update_data = data.model_dump(exclude_unset=True)
    await dal.update_data(workflow_id, update_data)
    
    return SuccessResponse(msg="更新成功")


@router.put("/{workflow_id}/draft", summary="保存草稿")
async def save_draft(
    workflow_id: int,
    draft_graph: dict = Body(..., description="草稿图结构"),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """保存工作流草稿"""
    dal = WorkflowDal(db)
    
    workflow = await dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权修改此工作流")
    
    await dal.update_data(workflow_id, {"draft_graph": draft_graph})
    
    return SuccessResponse(msg="草稿已保存")


@router.post("/{workflow_id}/publish", summary="发布工作流")
async def publish_workflow(
    workflow_id: int,
    data: WorkflowPublish = Body(default=WorkflowPublish()),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """发布工作流新版本"""
    dal = WorkflowDal(db)
    
    workflow = await dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权发布此工作流")
    
    if not workflow.draft_graph:
        return ErrorResponse(msg="没有可发布的草稿")
    
    try:
        new_version = await dal.publish_version(
            workflow_id=workflow_id,
            user_id=auth.user.id,
            change_message=data.change_message
        )
        
        return SuccessResponse(data={"version": new_version}, msg=f"已发布 v{new_version}")
    except ValueError as e:
        return ErrorResponse(msg=str(e))


@router.delete("/{workflow_id}", summary="删除工作流")
async def delete_workflow(
    workflow_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """删除工作流"""
    dal = WorkflowDal(db)
    
    workflow = await dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权删除此工作流")
    
    await dal.delete_datas([workflow_id])
    
    return SuccessResponse(msg="删除成功")


@router.get("/{workflow_id}/versions", summary="获取版本历史")
async def get_workflow_versions(
    workflow_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工作流版本历史"""
    workflow_dal = WorkflowDal(db)
    version_dal = WorkflowVersionDal(db)
    
    workflow = await workflow_dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权访问此工作流")
    
    offset = (page - 1) * limit
    versions = await version_dal.get_version_list(
        workflow_id=workflow_id,
        limit=limit,
        offset=offset
    )
    
    return SuccessResponse(data=[
        {
            "id": v.id,
            "version": v.version,
            "change_message": v.change_message,
            "is_current": v.is_current,
            "created_by": v.created_by,
            "created_at": v.create_datetime.isoformat() if v.create_datetime else None
        }
        for v in versions
    ])


@router.get("/{workflow_id}/versions/{version}", summary="获取特定版本")
async def get_workflow_version(
    workflow_id: int,
    version: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工作流特定版本详情"""
    workflow_dal = WorkflowDal(db)
    version_dal = WorkflowVersionDal(db)
    
    workflow = await workflow_dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权访问此工作流")
    
    version_obj = await version_dal.get_version(workflow_id, version)
    
    if not version_obj:
        return ErrorResponse(msg=f"版本 v{version} 不存在")
    
    return SuccessResponse(data={
        "id": version_obj.id,
        "version": version_obj.version,
        "graph": version_obj.graph,
        "environment_vars": version_obj.environment_vars,
        "features": version_obj.features,
        "change_message": version_obj.change_message,
        "is_current": version_obj.is_current,
        "created_by": version_obj.created_by,
        "created_at": version_obj.create_datetime.isoformat() if version_obj.create_datetime else None
    })


@router.post("/{workflow_id}/versions/{version}/restore", summary="回滚到指定版本")
async def restore_workflow_version(
    workflow_id: int,
    version: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """将指定版本的内容复制到草稿"""
    workflow_dal = WorkflowDal(db)
    version_dal = WorkflowVersionDal(db)
    
    workflow = await workflow_dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权修改此工作流")
    
    version_obj = await version_dal.get_version(workflow_id, version)
    
    if not version_obj:
        return ErrorResponse(msg=f"版本 v{version} 不存在")
    
    # 将版本内容复制到草稿
    await workflow_dal.update_data(workflow_id, {
        "draft_graph": version_obj.graph,
        "environment_vars": version_obj.environment_vars,
        "features": version_obj.features
    })
    
    return SuccessResponse(msg=f"已将 v{version} 内容复制到草稿，可继续编辑后发布")

