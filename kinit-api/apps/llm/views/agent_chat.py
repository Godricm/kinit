#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : agent_chat.py
# @IDE            : PyCharm
# @desc           : Agent对话API接口

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from loguru import logger

from core.database import get_db
from utils.response import SuccessResponse, ErrorResponse
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth

from apps.llm.services.agent_chat_service import AgentChatService
from apps.llm.agents import AgentOrchestrator, AgentType

router = APIRouter()


# ==================== 请求Schema ====================

class AgentChatRequest(BaseModel):
    """Agent对话请求"""
    app_id: int = Field(..., description="应用ID")
    conversation_id: Optional[int] = Field(None, description="对话ID（不传则创建新对话）")
    message: str = Field(..., min_length=1, description="用户消息")
    system_prompt: Optional[str] = Field(None, description="系统提示（覆盖应用默认）")
    agent_type: str = Field("react", description="Agent类型：react/function_calling/plan_solve/reflection")
    tools: Optional[List[str]] = Field(None, description="启用的工具列表（不传则使用应用配置或全部）")
    max_iterations: int = Field(10, ge=1, le=50, description="最大迭代次数")

    class Config:
        json_schema_extra = {
            "example": {
                "app_id": 1,
                "message": "帮我计算 123 * 456 等于多少",
                "agent_type": "react",
                "tools": ["calculator", "web_search"],
                "max_iterations": 10
            }
        }


# ==================== API接口 ====================

@router.post("/agent/chat", summary="Agent模式对话（流式）")
async def agent_chat_stream(
    request: AgentChatRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """
    Agent模式对话接口（SSE流式响应）
    
    支持的Agent类型：
    - react: ReAct范式（推理+行动交替循环）
    - function_calling: OpenAI Function Calling
    - plan_solve: Plan-and-Solve（先规划后执行）
    - reflection: Reflection（自我反思改进）
    
    返回的事件类型：
    - message_start: 对话开始
    - agent_thought: Agent思考过程
    - tool_call_start: 工具调用开始
    - tool_call_end: 工具调用结束
    - message: 消息内容
    - plan_created: 执行计划创建（Plan-Solve模式）
    - reflection: 反思结果（Reflection模式）
    - error: 错误信息
    - done: 对话完成
    """
    service = AgentChatService(db)
    
    # 转换请求格式
    from apps.llm.schemas.chat import ChatRequest
    chat_request = ChatRequest(
        app_id=request.app_id,
        conversation_id=request.conversation_id,
        message=request.message,
        system_prompt=request.system_prompt
    )
    
    return StreamingResponse(
        service.agent_chat_stream(
            request=chat_request,
            user_id=auth.user.id,
            agent_type=request.agent_type,
            tools=request.tools,
            max_iterations=request.max_iterations
        ),
        media_type="text/event-stream"
    )


@router.get("/agent/types", summary="获取支持的Agent类型")
async def get_agent_types(
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取支持的Agent类型列表"""
    types = AgentOrchestrator.get_available_agent_types()
    return SuccessResponse(data=types)


@router.get("/agent/tools", summary="获取可用的工具列表")
async def get_available_tools(
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取所有可用的工具列表"""
    from apps.llm.tools import ToolManager
    
    manager = ToolManager()
    manager.load_builtin_tools()
    
    tools = []
    for tool in manager.get_all_tools():
        tools.append({
            "name": tool.name,
            "label": tool.label,
            "description": tool.description,
            "category": tool.category,
            "parameters": [
                {
                    "name": p.name,
                    "type": p.type.value,
                    "description": p.description,
                    "required": p.required,
                    "default": p.default
                }
                for p in tool.parameters
            ]
        })
    
    return SuccessResponse(data=tools)


@router.post("/agent/test-tool", summary="测试工具")
async def test_tool(
    tool_name: str = Body(..., embed=True, description="工具名称"),
    parameters: dict = Body(default={}, embed=True, description="工具参数"),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """测试工具执行"""
    from apps.llm.tools import ToolManager
    import time
    
    manager = ToolManager()
    manager.load_builtin_tools()
    
    start_time = time.time()
    result = await manager.invoke(tool_name, **parameters)
    latency_ms = (time.time() - start_time) * 1000
    
    return SuccessResponse(data={
        "success": result.success,
        "output": result.output,
        "data": result.data,
        "error": result.error,
        "latency_ms": round(latency_ms, 2)
    })


@router.get("/agent/statistics", summary="获取Agent调用统计")
async def get_agent_statistics(
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工具调用统计信息"""
    from apps.llm.tools import ToolManager
    
    manager = ToolManager()
    stats = manager.get_statistics()
    
    return SuccessResponse(data=stats)

