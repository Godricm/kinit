#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : tool.py
# @IDE            : PyCharm
# @desc           : 工具API接口

import time
from typing import List
from fastapi import APIRouter, Depends, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from core.database import get_db
from utils.response import SuccessResponse, ErrorResponse
from apps.vadmin.auth.utils.current import AllUserAuth, FullAdminAuth
from apps.vadmin.auth.utils.validation.auth import Auth

from apps.llm.crud.tool import ToolDal, AppToolDal
from apps.llm.schemas.tool import (
    ToolCreate, ToolUpdate, ToolOut, ToolSimpleOut,
    AppToolCreate, AppToolUpdate, AppToolOut, AppToolBatchSet,
    ToolTestRequest, ToolTestResponse,
    ToolDefinitionOut, OpenAIFunctionOut
)
from apps.llm.tools import ToolManager

router = APIRouter()


# ==================== 工具管理 ====================

@router.get("/tools", summary="获取工具列表")
async def get_tools(
    category: str = Query(None, description="工具分类"),
    tool_type: str = Query(None, description="工具类型：builtin/custom/api"),
    is_enabled: bool = Query(None, description="是否启用"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工具列表"""
    dal = ToolDal(db)
    
    # 构建查询条件
    v_where = []
    if category:
        from apps.llm.models.tool import Tool
        v_where.append(Tool.category == category)
    if tool_type:
        from apps.llm.models.tool import Tool
        v_where.append(Tool.type == tool_type)
    if is_enabled is not None:
        from apps.llm.models.tool import Tool
        v_where.append(Tool.is_enabled == is_enabled)
    
    datas, count = await dal.get_datas(
        page=page,
        limit=limit,
        v_where=v_where,
        v_return_count=True
    )
    
    return SuccessResponse(data=datas, count=count)


@router.get("/tools/{tool_id}", summary="获取工具详情")
async def get_tool(
    tool_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工具详情"""
    dal = ToolDal(db)
    tool = await dal.get_data(tool_id, v_schema=ToolOut)
    
    if not tool:
        return ErrorResponse(msg="工具不存在")
    
    return SuccessResponse(data=tool)


@router.post("/tools", summary="创建工具")
async def create_tool(
    data: ToolCreate,
    auth: Auth = Depends(FullAdminAuth()),
    db: AsyncSession = Depends(get_db)
):
    """创建自定义工具"""
    dal = ToolDal(db)
    
    # 检查名称是否已存在
    existing = await dal.get_by_name(data.name)
    if existing:
        return ErrorResponse(msg=f"工具名称 '{data.name}' 已存在")
    
    # 创建工具
    from apps.llm.models.tool import Tool
    tool = Tool(
        **data.model_dump(),
        is_builtin=False,
        created_by=auth.user.id
    )
    
    db.add(tool)
    await db.flush()
    await db.commit()
    
    return SuccessResponse(data={"id": tool.id}, msg="创建成功")


@router.put("/tools/{tool_id}", summary="更新工具")
async def update_tool(
    tool_id: int,
    data: ToolUpdate,
    auth: Auth = Depends(FullAdminAuth()),
    db: AsyncSession = Depends(get_db)
):
    """更新工具"""
    dal = ToolDal(db)
    tool = await dal.get_data(tool_id)
    
    if not tool:
        return ErrorResponse(msg="工具不存在")
    
    # 内置工具不允许修改部分字段
    if tool.is_builtin:
        # 只允许修改 is_enabled
        if data.model_dump(exclude_none=True, exclude={"is_enabled"}):
            return ErrorResponse(msg="内置工具只能修改启用状态")
    
    # 更新
    update_data = data.model_dump(exclude_none=True)
    await dal.put_data(tool_id, update_data)
    await db.commit()
    
    return SuccessResponse(msg="更新成功")


@router.delete("/tools/{tool_id}", summary="删除工具")
async def delete_tool(
    tool_id: int,
    auth: Auth = Depends(FullAdminAuth()),
    db: AsyncSession = Depends(get_db)
):
    """删除工具"""
    dal = ToolDal(db)
    tool = await dal.get_data(tool_id)
    
    if not tool:
        return ErrorResponse(msg="工具不存在")
    
    if tool.is_builtin:
        return ErrorResponse(msg="内置工具不能删除")
    
    await dal.delete_datas([tool_id], soft=True)
    await db.commit()
    
    return SuccessResponse(msg="删除成功")


# ==================== 工具测试 ====================

@router.post("/tools/test", summary="测试工具")
async def test_tool(
    data: ToolTestRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """测试工具执行"""
    manager = ToolManager()
    manager.load_builtin_tools()
    
    start_time = time.time()
    result = await manager.invoke(data.tool_name, **data.parameters)
    latency_ms = (time.time() - start_time) * 1000
    
    return SuccessResponse(data=ToolTestResponse(
        success=result.success,
        output=result.output,
        data=result.data,
        error=result.error,
        latency_ms=latency_ms
    ))


# ==================== 工具定义 ====================

@router.get("/tools/definitions/all", summary="获取所有工具定义")
async def get_tool_definitions(
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取所有工具定义（用于LLM）"""
    manager = ToolManager()
    manager.load_builtin_tools()
    
    definitions = manager.get_tool_definitions()
    
    return SuccessResponse(data=[
        ToolDefinitionOut(
            name=d.name,
            label=d.label,
            description=d.description,
            category=d.category,
            parameters=d.to_json_schema()
        )
        for d in definitions
    ])


@router.get("/tools/openai-functions", summary="获取OpenAI Function格式")
async def get_openai_functions(
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取OpenAI Function Calling格式的工具定义"""
    manager = ToolManager()
    manager.load_builtin_tools()
    
    functions = manager.get_openai_functions()
    
    return SuccessResponse(data=functions)


# ==================== 工具分类 ====================

@router.get("/tools/categories", summary="获取工具分类")
async def get_tool_categories(
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取工具分类列表"""
    categories = [
        {"value": "general", "label": "通用工具"},
        {"value": "search", "label": "搜索工具"},
        {"value": "code", "label": "代码工具"},
        {"value": "math", "label": "数学工具"},
        {"value": "data", "label": "数据工具"},
        {"value": "utility", "label": "实用工具"},
    ]
    
    return SuccessResponse(data=categories)


# ==================== 应用工具管理 ====================

@router.get("/apps/{app_id}/tools", summary="获取应用的工具列表")
async def get_app_tools(
    app_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """获取应用配置的工具列表"""
    dal = AppToolDal(db)
    app_tools = await dal.get_app_tools(app_id)
    
    # 加载关联的工具信息
    result = []
    for app_tool in app_tools:
        tool_dal = ToolDal(db)
        tool = await tool_dal.get_data(app_tool.tool_id)
        
        result.append({
            "id": app_tool.id,
            "app_id": app_tool.app_id,
            "tool_id": app_tool.tool_id,
            "config_override": app_tool.config_override,
            "is_enabled": app_tool.is_enabled,
            "priority": app_tool.priority,
            "tool": {
                "id": tool.id,
                "name": tool.name,
                "label": tool.label,
                "description": tool.description,
                "icon": tool.icon,
                "category": tool.category,
                "is_builtin": tool.is_builtin,
                "is_enabled": tool.is_enabled
            } if tool else None
        })
    
    return SuccessResponse(data=result)


@router.post("/apps/{app_id}/tools", summary="为应用添加工具")
async def add_app_tool(
    app_id: int,
    data: AppToolCreate,
    auth: Auth = Depends(FullAdminAuth()),
    db: AsyncSession = Depends(get_db)
):
    """为应用添加工具"""
    dal = AppToolDal(db)
    
    app_tool = await dal.add_tool_to_app(
        app_id=app_id,
        tool_id=data.tool_id,
        config_override=data.config_override,
        priority=data.priority
    )
    await db.commit()
    
    return SuccessResponse(data={"id": app_tool.id}, msg="添加成功")


@router.put("/apps/{app_id}/tools/{tool_id}", summary="更新应用工具配置")
async def update_app_tool(
    app_id: int,
    tool_id: int,
    data: AppToolUpdate,
    auth: Auth = Depends(FullAdminAuth()),
    db: AsyncSession = Depends(get_db)
):
    """更新应用工具配置"""
    dal = AppToolDal(db)
    
    app_tool = await dal.update_tool_config(
        app_id=app_id,
        tool_id=tool_id,
        config_override=data.config_override or {}
    )
    
    if not app_tool:
        return ErrorResponse(msg="应用工具关联不存在")
    
    if data.is_enabled is not None:
        app_tool.is_enabled = data.is_enabled
    if data.priority is not None:
        app_tool.priority = data.priority
    
    await db.commit()
    
    return SuccessResponse(msg="更新成功")


@router.delete("/apps/{app_id}/tools/{tool_id}", summary="从应用移除工具")
async def remove_app_tool(
    app_id: int,
    tool_id: int,
    auth: Auth = Depends(FullAdminAuth()),
    db: AsyncSession = Depends(get_db)
):
    """从应用移除工具"""
    dal = AppToolDal(db)
    
    success = await dal.remove_tool_from_app(app_id, tool_id)
    await db.commit()
    
    if not success:
        return ErrorResponse(msg="应用工具关联不存在")
    
    return SuccessResponse(msg="移除成功")


@router.post("/apps/{app_id}/tools/batch", summary="批量设置应用工具")
async def batch_set_app_tools(
    app_id: int,
    data: AppToolBatchSet,
    auth: Auth = Depends(FullAdminAuth()),
    db: AsyncSession = Depends(get_db)
):
    """批量设置应用的工具（覆盖现有配置）"""
    dal = AppToolDal(db)
    
    app_tools = await dal.batch_set_app_tools(app_id, data.tool_ids)
    await db.commit()
    
    return SuccessResponse(data={"count": len(app_tools)}, msg="设置成功")

