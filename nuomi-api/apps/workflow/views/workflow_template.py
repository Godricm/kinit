#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_template.py
# @IDE            : PyCharm
# @desc           : 模板市场 API

from fastapi import APIRouter, Depends, Body, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from core.dependencies import get_db
from utils.response import SuccessResponse, ErrorResponse
from apps.vadmin.auth.utils.current import AllUserAuth, OpenAuth
from apps.vadmin.auth.utils.validation.auth import Auth

from apps.workflow.services.template_service import TemplateService

router = APIRouter()


# ============ 请求模型 ============

class CreateTemplateRequest(BaseModel):
    """创建模板请求"""
    name: str = Field(..., description="模板名称")
    description: Optional[str] = None
    category: str = Field(default="general", description="分类")
    tags: List[str] = Field(default_factory=list, description="标签")
    graph: Dict[str, Any] = Field(..., description="工作流图")
    readme: Optional[str] = None
    is_public: bool = Field(default=False, description="是否公开")


class CreateFromWorkflowRequest(BaseModel):
    """从工作流创建模板"""
    workflow_id: int = Field(..., description="工作流ID")
    name: str = Field(..., description="模板名称")
    description: Optional[str] = None
    category: str = Field(default="general", description="分类")
    tags: List[str] = Field(default_factory=list, description="标签")
    is_public: bool = Field(default=False, description="是否公开")


class UseTemplateRequest(BaseModel):
    """使用模板请求"""
    workflow_name: str = Field(..., description="新工作流名称")


class AddReviewRequest(BaseModel):
    """添加评论请求"""
    rating: int = Field(..., ge=1, le=5, description="评分 1-5")
    content: Optional[str] = None


# ============ 模板市场 ============

@router.get("/templates", summary="搜索模板")
async def search_templates(
    keyword: Optional[str] = Query(None, description="关键词"),
    category: Optional[str] = Query(None, description="分类"),
    is_official: Optional[bool] = Query(None, description="官方模板"),
    is_featured: Optional[bool] = Query(None, description="推荐模板"),
    order_by: str = Query("use_count", description="排序: use_count/rating/latest/like_count"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """搜索公开模板"""
    service = TemplateService(db)
    result = await service.search_templates(
        keyword=keyword,
        category=category,
        is_official=is_official,
        is_featured=is_featured,
        order_by=order_by,
        page=page,
        limit=limit
    )
    
    return SuccessResponse(data={
        "items": [
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "category": t.category,
                "tags": t.tags,
                "icon": t.icon,
                "cover_image": t.cover_image,
                "version": t.version,
                "is_official": t.is_official,
                "is_featured": t.is_featured,
                "use_count": t.use_count,
                "like_count": t.like_count,
                "rating": t.rating,
                "rating_count": t.rating_count
            }
            for t in result["items"]
        ],
        "total": result["total"],
        "page": result["page"],
        "limit": result["limit"]
    })


@router.get("/templates/featured", summary="获取推荐模板")
async def get_featured_templates(
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db)
):
    """获取推荐模板列表"""
    service = TemplateService(db)
    templates = await service.get_featured_templates(limit)
    
    return SuccessResponse(data=[
        {
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "category": t.category,
            "icon": t.icon,
            "cover_image": t.cover_image,
            "use_count": t.use_count,
            "rating": t.rating
        }
        for t in templates
    ])


@router.get("/templates/categories", summary="获取模板分类")
async def get_categories(db: AsyncSession = Depends(get_db)):
    """获取模板分类及数量"""
    service = TemplateService(db)
    categories = await service.get_categories()
    return SuccessResponse(data=categories)


@router.get("/templates/{template_id}", summary="获取模板详情")
async def get_template(
    template_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取模板详情"""
    service = TemplateService(db)
    template = await service.get_template(template_id)
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    return SuccessResponse(data={
        "id": template.id,
        "name": template.name,
        "description": template.description,
        "category": template.category,
        "tags": template.tags,
        "graph": template.graph,
        "features": template.features,
        "default_inputs": template.default_inputs,
        "icon": template.icon,
        "cover_image": template.cover_image,
        "readme": template.readme,
        "version": template.version,
        "changelog": template.changelog,
        "is_public": template.is_public,
        "is_official": template.is_official,
        "is_featured": template.is_featured,
        "use_count": template.use_count,
        "like_count": template.like_count,
        "rating": template.rating,
        "rating_count": template.rating_count,
        "created_at": template.create_datetime.isoformat() if template.create_datetime else None
    })


@router.post("/templates", summary="创建模板")
async def create_template(
    request: CreateTemplateRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """创建新模板"""
    service = TemplateService(db)
    
    template = await service.create_template(
        name=request.name,
        graph=request.graph,
        description=request.description,
        category=request.category,
        tags=request.tags,
        readme=request.readme,
        is_public=request.is_public,
        created_by=auth.user.id
    )
    
    return SuccessResponse(data={"id": template.id}, msg="模板创建成功")


@router.post("/templates/from-workflow", summary="从工作流创建模板")
async def create_from_workflow(
    request: CreateFromWorkflowRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """从现有工作流创建模板"""
    service = TemplateService(db)
    
    template = await service.create_from_workflow(
        workflow_id=request.workflow_id,
        name=request.name,
        description=request.description,
        category=request.category,
        tags=request.tags,
        created_by=auth.user.id
    )
    
    if not template:
        raise HTTPException(status_code=404, detail="工作流不存在或没有图数据")
    
    return SuccessResponse(data={"id": template.id}, msg="模板创建成功")


@router.post("/templates/{template_id}/use", summary="使用模板")
async def use_template(
    template_id: int,
    request: UseTemplateRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """使用模板创建新工作流"""
    service = TemplateService(db)
    
    workflow_id = await service.use_template(
        template_id=template_id,
        workflow_name=request.workflow_name,
        created_by=auth.user.id
    )
    
    if not workflow_id:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    return SuccessResponse(data={"workflow_id": workflow_id}, msg="工作流创建成功")


@router.delete("/templates/{template_id}", summary="删除模板")
async def delete_template(
    template_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """删除模板"""
    service = TemplateService(db)
    
    template = await service.get_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    # 检查权限
    if template.created_by != auth.user.id:
        raise HTTPException(status_code=403, detail="无权删除此模板")
    
    await service.delete_template(template_id)
    return SuccessResponse(msg="删除成功")


# ============ 评论和点赞 ============

@router.post("/templates/{template_id}/review", summary="添加评论")
async def add_review(
    template_id: int,
    request: AddReviewRequest,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """为模板添加评论"""
    service = TemplateService(db)
    
    review = await service.add_review(
        template_id=template_id,
        user_id=auth.user.id,
        rating=request.rating,
        content=request.content
    )
    
    return SuccessResponse(data={"id": review.id}, msg="评论成功")


@router.post("/templates/{template_id}/like", summary="点赞/取消点赞")
async def toggle_like(
    template_id: int,
    auth: Auth = Depends(AllUserAuth()),
    db: AsyncSession = Depends(get_db)
):
    """切换点赞状态"""
    service = TemplateService(db)
    is_liked = await service.toggle_like(template_id, auth.user.id)
    return SuccessResponse(data={"is_liked": is_liked})


@router.get("/templates/{template_id}/reviews", summary="获取评论列表")
async def get_reviews(
    template_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """获取模板评论列表"""
    service = TemplateService(db)
    reviews = await service.get_reviews(template_id, page, limit)
    
    return SuccessResponse(data=[
        {
            "id": r.id,
            "user_id": r.user_id,
            "rating": r.rating,
            "content": r.content,
            "is_liked": r.is_liked,
            "created_at": r.create_datetime.isoformat() if r.create_datetime else None
        }
        for r in reviews
    ])

