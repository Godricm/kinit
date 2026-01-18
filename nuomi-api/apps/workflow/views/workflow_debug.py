#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_debug.py
# @IDE            : PyCharm
# @desc           : 工作流调试 API

from fastapi import APIRouter, Depends, Body, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from core.dependencies import get_db
from utils.response import SuccessResponse, ErrorResponse
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth

from apps.workflow.engines.debugger import DebugMode, DebugCommand
from apps.workflow.engines.graph_engine import GraphEngine
from apps.workflow.crud import WorkflowDal, WorkflowRunDal

router = APIRouter()

# 存储运行中的调试会话
_debug_sessions: Dict[str, GraphEngine] = {}


class DebugRunRequest(BaseModel):
    """调试运行请求"""
    inputs: Dict[str, Any] = Field(default_factory=dict, description="输入变量")
    breakpoints: List[str] = Field(default_factory=list, description="断点节点ID列表")
    mode: str = Field(default="debug", description="调试模式: debug/step")


class DebugCommandRequest(BaseModel):
    """调试命令请求"""
    command: str = Field(..., description="调试命令: continue/step_over/stop/inspect")
    params: Optional[Dict[str, Any]] = Field(default=None, description="命令参数")


class BreakpointRequest(BaseModel):
    """断点请求"""
    node_id: str = Field(..., description="节点ID")
    condition: Optional[str] = Field(default=None, description="条件表达式")


@router.post("/{workflow_id}/debug/start", summary="启动调试运行")
async def start_debug_run(
    workflow_id: int,
    request: DebugRunRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """
    启动调试模式运行工作流
    
    - 支持设置初始断点
    - 支持单步模式
    """
    workflow_dal = WorkflowDal(db)
    workflow = await workflow_dal.get_data(workflow_id)
    
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    # 获取图结构
    graph = workflow.draft_graph or {}
    if not graph:
        raise HTTPException(status_code=400, detail="工作流图为空")
    
    # 创建图执行引擎
    engine = GraphEngine(
        db=db,
        workflow_id=workflow_id,
        workflow_version=workflow.current_version or 0,
        graph=graph,
        inputs=request.inputs,
        environment_vars=workflow.environment_vars or {},
        user_id=auth.user.id
    )
    
    # 启用调试模式
    debug_mode = DebugMode.STEP if request.mode == "step" else DebugMode.DEBUG
    engine.enable_debug(mode=debug_mode, breakpoints=request.breakpoints)
    
    # 保存调试会话
    run_id = engine.run_id
    _debug_sessions[run_id] = engine
    
    return SuccessResponse(data={
        "run_id": run_id,
        "mode": debug_mode.value,
        "breakpoints": request.breakpoints,
        "message": "调试会话已创建，请调用 /debug/execute 开始执行"
    })


@router.post("/debug/{run_id}/execute", summary="执行调试（流式）")
async def execute_debug_run(
    run_id: str,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """
    执行调试运行
    
    返回 SSE 流式事件
    """
    from fastapi.responses import StreamingResponse
    
    engine = _debug_sessions.get(run_id)
    if not engine:
        raise HTTPException(status_code=404, detail="调试会话不存在")
    
    async def event_generator():
        try:
            async for event in engine.run():
                yield event.to_sse()
        except Exception as e:
            yield f"data: {{'event': 'error', 'data': {{'message': '{str(e)}'}}}}\n\n"
        finally:
            # 清理会话
            if run_id in _debug_sessions:
                del _debug_sessions[run_id]
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/debug/{run_id}/command", summary="发送调试命令")
async def send_debug_command(
    run_id: str,
    request: DebugCommandRequest,
    auth: Auth = Depends(AllUserAuth())
):
    """
    发送调试命令
    
    支持的命令：
    - continue: 继续执行到下一个断点
    - step_over: 单步执行
    - stop: 停止执行
    - inspect: 查看当前变量
    """
    engine = _debug_sessions.get(run_id)
    if not engine:
        raise HTTPException(status_code=404, detail="调试会话不存在")
    
    if not engine.debugger:
        raise HTTPException(status_code=400, detail="调试器未启用")
    
    try:
        command = DebugCommand(request.command)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"无效的命令: {request.command}")
    
    result = await engine.send_debug_command(command, request.params)
    
    return SuccessResponse(data={
        "command": request.command,
        "result": result,
        "state": engine.get_debug_state()
    })


@router.get("/debug/{run_id}/state", summary="获取调试状态")
async def get_debug_state(
    run_id: str,
    auth: Auth = Depends(AllUserAuth())
):
    """获取当前调试状态"""
    engine = _debug_sessions.get(run_id)
    if not engine:
        raise HTTPException(status_code=404, detail="调试会话不存在")
    
    state = engine.get_debug_state()
    if not state:
        raise HTTPException(status_code=400, detail="调试器未启用")
    
    return SuccessResponse(data=state)


@router.post("/debug/{run_id}/breakpoint", summary="添加断点")
async def add_breakpoint(
    run_id: str,
    request: BreakpointRequest,
    auth: Auth = Depends(AllUserAuth())
):
    """在运行时添加断点"""
    engine = _debug_sessions.get(run_id)
    if not engine:
        raise HTTPException(status_code=404, detail="调试会话不存在")
    
    if not engine.debugger:
        raise HTTPException(status_code=400, detail="调试器未启用")
    
    bp = engine.debugger.add_breakpoint(request.node_id, request.condition)
    
    return SuccessResponse(data={
        "node_id": bp.node_id,
        "condition": bp.condition,
        "enabled": bp.enabled
    })


@router.delete("/debug/{run_id}/breakpoint/{node_id}", summary="删除断点")
async def remove_breakpoint(
    run_id: str,
    node_id: str,
    auth: Auth = Depends(AllUserAuth())
):
    """删除断点"""
    engine = _debug_sessions.get(run_id)
    if not engine:
        raise HTTPException(status_code=404, detail="调试会话不存在")
    
    if not engine.debugger:
        raise HTTPException(status_code=400, detail="调试器未启用")
    
    removed = engine.debugger.remove_breakpoint(node_id)
    
    return SuccessResponse(data={
        "removed": removed,
        "node_id": node_id
    })


@router.get("/debug/{run_id}/variables", summary="获取变量快照")
async def get_variables(
    run_id: str,
    limit: int = 10,
    auth: Auth = Depends(AllUserAuth())
):
    """获取变量快照历史"""
    engine = _debug_sessions.get(run_id)
    if not engine:
        raise HTTPException(status_code=404, detail="调试会话不存在")
    
    if not engine.debugger:
        raise HTTPException(status_code=400, detail="调试器未启用")
    
    snapshots = engine.debugger.get_variable_snapshots(limit)
    
    return SuccessResponse(data={
        "snapshots": snapshots,
        "count": len(snapshots)
    })


@router.get("/debug/{run_id}/history", summary="获取执行历史")
async def get_execution_history(
    run_id: str,
    limit: int = 50,
    auth: Auth = Depends(AllUserAuth())
):
    """获取执行历史"""
    engine = _debug_sessions.get(run_id)
    if not engine:
        raise HTTPException(status_code=404, detail="调试会话不存在")
    
    if not engine.debugger:
        raise HTTPException(status_code=400, detail="调试器未启用")
    
    history = engine.debugger.get_history(limit)
    
    return SuccessResponse(data={
        "history": history,
        "count": len(history)
    })


@router.get("/debug/sessions", summary="获取所有调试会话")
async def list_debug_sessions(
    auth: Auth = Depends(AllUserAuth())
):
    """获取当前所有活跃的调试会话"""
    sessions = []
    for run_id, engine in _debug_sessions.items():
        state = engine.get_debug_state()
        sessions.append({
            "run_id": run_id,
            "workflow_id": engine.workflow_id,
            "state": state
        })
    
    return SuccessResponse(data={
        "sessions": sessions,
        "count": len(sessions)
    })

