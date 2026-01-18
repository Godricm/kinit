#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_run.py
# @IDE            : PyCharm
# @desc           : 工作流执行 API

from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, Body, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from db.db_base import get_db
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation import Auth
from utils.response import SuccessResponse, ErrorResponse

from apps.workflow.crud import WorkflowDal, WorkflowVersionDal, WorkflowRunDal
from apps.workflow.engines import GraphEngine
from apps.workflow.schemas import WorkflowRunCreate, WorkflowRunOut

router = APIRouter()


@router.post("/{workflow_id}/run", summary="执行工作流")
async def run_workflow(
    workflow_id: int,
    data: WorkflowRunCreate = Body(default=WorkflowRunCreate()),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """
    执行工作流（非流式）
    
    返回执行结果
    """
    workflow_dal = WorkflowDal(db)
    version_dal = WorkflowVersionDal(db)
    
    workflow = await workflow_dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权执行此工作流")
    
    if workflow.current_version == 0:
        return ErrorResponse(msg="工作流尚未发布，请先发布")
    
    # 获取当前版本
    current_version = await version_dal.get_current_version(workflow_id)
    
    if not current_version:
        return ErrorResponse(msg="找不到已发布的版本")
    
    # 创建图执行引擎
    engine = GraphEngine(
        db=db,
        workflow_id=workflow_id,
        workflow_version=current_version.version,
        graph=current_version.graph,
        inputs=data.inputs or {},
        environment_vars=workflow.environment_vars or {},
        user_id=auth.user.id
    )
    
    # 执行并收集结果
    final_outputs = {}
    final_status = "succeeded"
    error_message = None
    
    async for event in engine.run():
        if event.event.value == "workflow_finished":
            final_outputs = event.data.get("outputs", {})
            final_status = event.data.get("status", "succeeded")
        elif event.event.value == "error":
            final_status = "failed"
            error_message = event.data.get("error")
    
    if final_status == "failed":
        return ErrorResponse(msg=error_message or "执行失败")
    
    return SuccessResponse(data={
        "run_id": engine.run_id,
        "status": final_status,
        "outputs": final_outputs,
        "elapsed_time": (engine.end_time - engine.start_time).total_seconds() if engine.end_time else 0,
        "total_tokens": engine.total_tokens,
        "total_steps": engine.total_steps
    })


@router.post("/{workflow_id}/run/stream", summary="流式执行工作流")
async def run_workflow_stream(
    workflow_id: int,
    data: WorkflowRunCreate = Body(default=WorkflowRunCreate()),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """
    流式执行工作流
    
    返回 SSE 事件流
    """
    workflow_dal = WorkflowDal(db)
    version_dal = WorkflowVersionDal(db)
    
    workflow = await workflow_dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权执行此工作流")
    
    if workflow.current_version == 0:
        return ErrorResponse(msg="工作流尚未发布，请先发布")
    
    # 获取当前版本
    current_version = await version_dal.get_current_version(workflow_id)
    
    if not current_version:
        return ErrorResponse(msg="找不到已发布的版本")
    
    # 创建图执行引擎
    engine = GraphEngine(
        db=db,
        workflow_id=workflow_id,
        workflow_version=current_version.version,
        graph=current_version.graph,
        inputs=data.inputs or {},
        environment_vars=workflow.environment_vars or {},
        user_id=auth.user.id
    )
    
    async def event_generator():
        async for event in engine.run():
            yield event.to_sse()
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/run/{run_id}", summary="获取执行记录")
async def get_workflow_run(
    run_id: str,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取执行记录详情"""
    run_dal = WorkflowRunDal(db)
    workflow_dal = WorkflowDal(db)
    
    run = await run_dal.get_by_uuid(run_id)
    
    if not run:
        return ErrorResponse(msg="执行记录不存在")
    
    # 检查权限
    workflow = await workflow_dal.get_data(run.workflow_id, v_return_none=True)
    if not workflow or workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权访问此执行记录")
    
    # 获取节点执行详情
    node_runs = await run_dal.get_node_runs(run.id)
    
    return SuccessResponse(data={
        "id": run.id,
        "uuid": run.uuid,
        "workflow_id": run.workflow_id,
        "workflow_version": run.workflow_version,
        "status": run.status,
        "inputs": run.inputs,
        "outputs": run.outputs,
        "error": run.error,
        "elapsed_time": run.elapsed_time,
        "total_tokens": run.total_tokens,
        "total_steps": run.total_steps,
        "trigger_type": run.trigger_type,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        "node_runs": [
            {
                "id": nr.id,
                "node_id": nr.node_id,
                "node_type": nr.node_type,
                "title": nr.title,
                "index": nr.index,
                "status": nr.status,
                "inputs": nr.inputs,
                "outputs": nr.outputs,
                "error": nr.error,
                "elapsed_time": nr.elapsed_time,
                "started_at": nr.started_at.isoformat() if nr.started_at else None,
                "finished_at": nr.finished_at.isoformat() if nr.finished_at else None
            }
            for nr in node_runs
        ]
    })


@router.post("/run/{run_id}/stop", summary="停止执行")
async def stop_workflow_run(
    run_id: str,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """停止工作流执行"""
    run_dal = WorkflowRunDal(db)
    workflow_dal = WorkflowDal(db)
    
    run = await run_dal.get_by_uuid(run_id)
    
    if not run:
        return ErrorResponse(msg="执行记录不存在")
    
    # 检查权限
    workflow = await workflow_dal.get_data(run.workflow_id, v_return_none=True)
    if not workflow or workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权操作此执行记录")
    
    if run.status != "running":
        return ErrorResponse(msg="只能停止运行中的工作流")
    
    # 更新状态
    from datetime import datetime
    await run_dal.update_data(run.id, {
        "status": "stopped",
        "finished_at": datetime.now()
    })
    
    return SuccessResponse(msg="已停止")


@router.get("/{workflow_id}/runs", summary="获取执行历史")
async def get_workflow_runs(
    workflow_id: int,
    status: Optional[str] = Query(None, description="状态过滤"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工作流执行历史"""
    workflow_dal = WorkflowDal(db)
    run_dal = WorkflowRunDal(db)
    
    workflow = await workflow_dal.get_data(workflow_id, v_return_none=True)
    
    if not workflow:
        return ErrorResponse(msg="工作流不存在")
    
    if workflow.created_by != auth.user.id:
        return ErrorResponse(msg="无权访问此工作流")
    
    offset = (page - 1) * limit
    runs = await run_dal.get_workflow_runs(
        workflow_id=workflow_id,
        status=status,
        limit=limit,
        offset=offset
    )
    
    return SuccessResponse(data=[
        {
            "id": run.id,
            "uuid": run.uuid,
            "workflow_version": run.workflow_version,
            "status": run.status,
            "elapsed_time": run.elapsed_time,
            "total_tokens": run.total_tokens,
            "total_steps": run.total_steps,
            "trigger_type": run.trigger_type,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "finished_at": run.finished_at.isoformat() if run.finished_at else None
        }
        for run in runs
    ])

