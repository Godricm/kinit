#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_trigger.py
# @IDE            : PyCharm
# @desc           : 工作流触发器 API

from fastapi import APIRouter, Depends, Body, HTTPException, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from core.dependencies import get_db
from utils.response import SuccessResponse, ErrorResponse
from apps.vadmin.auth.utils.current import AllUserAuth, OpenAuth
from apps.vadmin.auth.utils.validation.auth import Auth

from apps.workflow.services.trigger_service import TriggerService
from apps.workflow.models.workflow_trigger import TriggerType

router = APIRouter()


# ============ 请求模型 ============

class CreateTriggerRequest(BaseModel):
    """创建触发器请求"""
    name: str = Field(..., description="触发器名称")
    trigger_type: str = Field(..., description="触发类型: schedule/webhook/event")
    config: Dict[str, Any] = Field(default_factory=dict, description="触发器配置")
    default_inputs: Dict[str, Any] = Field(default_factory=dict, description="默认输入")


class UpdateTriggerRequest(BaseModel):
    """更新触发器请求"""
    name: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    default_inputs: Optional[Dict[str, Any]] = None
    cron_expression: Optional[str] = None
    timezone: Optional[str] = None
    max_retries: Optional[int] = None
    retry_delay: Optional[int] = None
    timeout: Optional[int] = None


# ============ 触发器管理 ============

@router.post("/workflows/{workflow_id}/triggers", summary="创建触发器")
async def create_trigger(
    workflow_id: int,
    request: CreateTriggerRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """创建工作流触发器"""
    service = TriggerService(db)
    
    trigger = await service.create_trigger(
        workflow_id=workflow_id,
        name=request.name,
        trigger_type=request.trigger_type,
        config=request.config,
        default_inputs=request.default_inputs,
        created_by=auth.user.id
    )
    
    return SuccessResponse(data={
        "id": trigger.id,
        "name": trigger.name,
        "trigger_type": trigger.trigger_type,
        "status": trigger.status,
        "webhook_path": trigger.webhook_path,
        "webhook_secret": trigger.webhook_secret,
        "cron_expression": trigger.cron_expression,
        "next_trigger_at": trigger.next_trigger_at.isoformat() if trigger.next_trigger_at else None
    })


@router.get("/workflows/{workflow_id}/triggers", summary="获取触发器列表")
async def list_triggers(
    workflow_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工作流的所有触发器"""
    service = TriggerService(db)
    triggers = await service.get_workflow_triggers(workflow_id)
    
    return SuccessResponse(data=[
        {
            "id": t.id,
            "name": t.name,
            "trigger_type": t.trigger_type,
            "status": t.status,
            "cron_expression": t.cron_expression,
            "webhook_path": t.webhook_path,
            "next_trigger_at": t.next_trigger_at.isoformat() if t.next_trigger_at else None,
            "last_triggered_at": t.last_triggered_at.isoformat() if t.last_triggered_at else None,
            "trigger_count": t.trigger_count,
            "success_count": t.success_count,
            "failure_count": t.failure_count
        }
        for t in triggers
    ])


@router.get("/triggers/{trigger_id}", summary="获取触发器详情")
async def get_trigger(
    trigger_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取触发器详情"""
    service = TriggerService(db)
    trigger = await service.get_trigger(trigger_id)
    
    if not trigger:
        raise HTTPException(status_code=404, detail="触发器不存在")
    
    return SuccessResponse(data={
        "id": trigger.id,
        "workflow_id": trigger.workflow_id,
        "name": trigger.name,
        "description": trigger.description,
        "trigger_type": trigger.trigger_type,
        "status": trigger.status,
        "config": trigger.config,
        "cron_expression": trigger.cron_expression,
        "timezone": trigger.timezone,
        "webhook_path": trigger.webhook_path,
        "webhook_secret": trigger.webhook_secret,
        "default_inputs": trigger.default_inputs,
        "max_retries": trigger.max_retries,
        "retry_delay": trigger.retry_delay,
        "timeout": trigger.timeout,
        "next_trigger_at": trigger.next_trigger_at.isoformat() if trigger.next_trigger_at else None,
        "last_triggered_at": trigger.last_triggered_at.isoformat() if trigger.last_triggered_at else None,
        "trigger_count": trigger.trigger_count,
        "success_count": trigger.success_count,
        "failure_count": trigger.failure_count
    })


@router.put("/triggers/{trigger_id}", summary="更新触发器")
async def update_trigger(
    trigger_id: int,
    request: UpdateTriggerRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """更新触发器"""
    service = TriggerService(db)
    
    updates = request.model_dump(exclude_unset=True)
    trigger = await service.update_trigger(trigger_id, updates)
    
    if not trigger:
        raise HTTPException(status_code=404, detail="触发器不存在")
    
    return SuccessResponse(msg="更新成功")


@router.delete("/triggers/{trigger_id}", summary="删除触发器")
async def delete_trigger(
    trigger_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """删除触发器"""
    service = TriggerService(db)
    deleted = await service.delete_trigger(trigger_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="触发器不存在")
    
    return SuccessResponse(msg="删除成功")


@router.post("/triggers/{trigger_id}/pause", summary="暂停触发器")
async def pause_trigger(
    trigger_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """暂停触发器"""
    service = TriggerService(db)
    await service.pause_trigger(trigger_id)
    return SuccessResponse(msg="触发器已暂停")


@router.post("/triggers/{trigger_id}/resume", summary="恢复触发器")
async def resume_trigger(
    trigger_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """恢复触发器"""
    service = TriggerService(db)
    await service.resume_trigger(trigger_id)
    return SuccessResponse(msg="触发器已恢复")


@router.post("/triggers/{trigger_id}/test", summary="测试触发器")
async def test_trigger(
    trigger_id: int,
    inputs: Dict[str, Any] = Body(default={}),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """手动测试触发器"""
    service = TriggerService(db)
    trigger = await service.get_trigger(trigger_id)
    
    if not trigger:
        raise HTTPException(status_code=404, detail="触发器不存在")
    
    run_id = await service.trigger_by_schedule(trigger_id)
    
    if run_id:
        return SuccessResponse(data={"run_id": run_id})
    else:
        raise HTTPException(status_code=500, detail="触发执行失败")


# ============ Webhook 端点 ============

@router.post("/webhook/{path:path}", summary="Webhook 触发")
async def webhook_trigger(
    path: str,
    request: Request,
    x_webhook_secret: Optional[str] = Header(None, alias="X-Webhook-Secret"),
    db: AsyncSession = Depends(get_db)
):
    """
    Webhook 触发端点
    
    通过 HTTP 请求触发工作流执行
    """
    # 获取请求体
    try:
        body = await request.json()
    except:
        body = {}
    
    webhook_path = f"/webhook/{path}"
    webhook_secret = x_webhook_secret or ""
    
    service = TriggerService(db)
    run_id = await service.trigger_by_webhook(
        webhook_path=webhook_path,
        webhook_secret=webhook_secret,
        data=body
    )
    
    if run_id:
        return SuccessResponse(data={
            "run_id": run_id,
            "message": "工作流已触发"
        })
    else:
        raise HTTPException(
            status_code=401,
            detail="Webhook 验证失败或触发器不存在"
        )

