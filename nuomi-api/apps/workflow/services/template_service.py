#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : template_service.py
# @IDE            : PyCharm
# @desc           : 模板市场服务

from typing import Dict, Any, List, Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, or_

from apps.workflow.models.workflow_template import WorkflowTemplate, TemplateReview, TemplateCategory
from apps.workflow.crud import WorkflowDal


class TemplateService:
    """
    模板市场服务
    
    管理工作流模板的发布、搜索和使用
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ============ 模板管理 ============
    
    async def create_template(
        self,
        name: str,
        graph: Dict[str, Any],
        description: str = None,
        category: str = TemplateCategory.GENERAL.value,
        tags: List[str] = None,
        created_by: int = None,
        **kwargs
    ) -> WorkflowTemplate:
        """创建模板"""
        template = WorkflowTemplate(
            name=name,
            description=description,
            category=category,
            tags=tags or [],
            graph=graph,
            created_by=created_by,
            **kwargs
        )
        
        self.db.add(template)
        await self.db.commit()
        await self.db.refresh(template)
        
        logger.info(f"创建模板: {name}")
        return template
    
    async def create_from_workflow(
        self,
        workflow_id: int,
        name: str,
        description: str = None,
        category: str = TemplateCategory.GENERAL.value,
        tags: List[str] = None,
        created_by: int = None
    ) -> Optional[WorkflowTemplate]:
        """从工作流创建模板"""
        workflow_dal = WorkflowDal(self.db)
        workflow = await workflow_dal.get_data(workflow_id)
        
        if not workflow:
            return None
        
        graph = workflow.draft_graph or workflow.published_graph
        if not graph:
            return None
        
        return await self.create_template(
            name=name,
            graph=graph,
            description=description or workflow.description,
            category=category,
            tags=tags,
            source_workflow_id=workflow_id,
            features=workflow.features,
            created_by=created_by
        )
    
    async def update_template(
        self,
        template_id: int,
        updates: Dict[str, Any]
    ) -> Optional[WorkflowTemplate]:
        """更新模板"""
        template = await self.db.get(WorkflowTemplate, template_id)
        if not template:
            return None
        
        for key, value in updates.items():
            if hasattr(template, key):
                setattr(template, key, value)
        
        await self.db.commit()
        await self.db.refresh(template)
        return template
    
    async def delete_template(self, template_id: int) -> bool:
        """删除模板"""
        template = await self.db.get(WorkflowTemplate, template_id)
        if not template:
            return False
        
        await self.db.delete(template)
        await self.db.commit()
        return True
    
    async def get_template(self, template_id: int) -> Optional[WorkflowTemplate]:
        """获取模板详情"""
        return await self.db.get(WorkflowTemplate, template_id)
    
    # ============ 模板搜索 ============
    
    async def search_templates(
        self,
        keyword: str = None,
        category: str = None,
        tags: List[str] = None,
        is_official: bool = None,
        is_featured: bool = None,
        order_by: str = "use_count",
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """搜索模板"""
        query = select(WorkflowTemplate).where(WorkflowTemplate.is_public == True)
        
        # 关键词搜索
        if keyword:
            query = query.where(
                or_(
                    WorkflowTemplate.name.ilike(f"%{keyword}%"),
                    WorkflowTemplate.description.ilike(f"%{keyword}%")
                )
            )
        
        # 分类筛选
        if category:
            query = query.where(WorkflowTemplate.category == category)
        
        # 官方模板
        if is_official is not None:
            query = query.where(WorkflowTemplate.is_official == is_official)
        
        # 推荐模板
        if is_featured is not None:
            query = query.where(WorkflowTemplate.is_featured == is_featured)
        
        # 排序
        if order_by == "use_count":
            query = query.order_by(WorkflowTemplate.use_count.desc())
        elif order_by == "rating":
            query = query.order_by(WorkflowTemplate.rating.desc())
        elif order_by == "latest":
            query = query.order_by(WorkflowTemplate.create_datetime.desc())
        elif order_by == "like_count":
            query = query.order_by(WorkflowTemplate.like_count.desc())
        
        # 统计总数
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # 分页
        query = query.offset((page - 1) * limit).limit(limit)
        result = await self.db.execute(query)
        templates = result.scalars().all()
        
        return {
            "items": list(templates),
            "total": total,
            "page": page,
            "limit": limit
        }
    
    async def get_featured_templates(self, limit: int = 10) -> List[WorkflowTemplate]:
        """获取推荐模板"""
        query = select(WorkflowTemplate).where(
            WorkflowTemplate.is_public == True,
            WorkflowTemplate.is_featured == True
        ).order_by(WorkflowTemplate.use_count.desc()).limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_categories(self) -> List[Dict[str, Any]]:
        """获取模板分类及数量"""
        query = select(
            WorkflowTemplate.category,
            func.count(WorkflowTemplate.id).label("count")
        ).where(
            WorkflowTemplate.is_public == True
        ).group_by(WorkflowTemplate.category)
        
        result = await self.db.execute(query)
        rows = result.all()
        
        return [
            {"category": row.category, "count": row.count, "label": self._get_category_label(row.category)}
            for row in rows
        ]
    
    def _get_category_label(self, category: str) -> str:
        """获取分类中文标签"""
        labels = {
            "general": "通用",
            "customer_service": "客服",
            "data_processing": "数据处理",
            "content_generation": "内容生成",
            "automation": "自动化",
            "analysis": "分析",
            "integration": "集成",
            "custom": "自定义"
        }
        return labels.get(category, category)
    
    # ============ 模板使用 ============
    
    async def use_template(
        self,
        template_id: int,
        workflow_name: str,
        created_by: int = None
    ) -> Optional[int]:
        """
        使用模板创建工作流
        
        返回新创建的工作流 ID
        """
        template = await self.get_template(template_id)
        if not template:
            return None
        
        workflow_dal = WorkflowDal(self.db)
        
        # 创建新工作流
        workflow = await workflow_dal.create_data({
            "name": workflow_name,
            "description": f"基于模板 [{template.name}] 创建",
            "draft_graph": template.graph,
            "features": template.features,
            "created_by": created_by
        })
        
        # 更新使用次数
        template.use_count += 1
        await self.db.commit()
        
        return workflow.id
    
    # ============ 评论和评分 ============
    
    async def add_review(
        self,
        template_id: int,
        user_id: int,
        rating: int,
        content: str = None
    ) -> TemplateReview:
        """添加评论"""
        review = TemplateReview(
            template_id=template_id,
            user_id=user_id,
            rating=rating,
            content=content
        )
        
        self.db.add(review)
        
        # 更新模板评分
        template = await self.get_template(template_id)
        if template:
            total_rating = template.rating * template.rating_count + rating
            template.rating_count += 1
            template.rating = total_rating / template.rating_count
        
        await self.db.commit()
        await self.db.refresh(review)
        return review
    
    async def toggle_like(self, template_id: int, user_id: int) -> bool:
        """切换点赞状态"""
        # 查找现有评论
        query = select(TemplateReview).where(
            TemplateReview.template_id == template_id,
            TemplateReview.user_id == user_id
        )
        result = await self.db.execute(query)
        review = result.scalar_one_or_none()
        
        template = await self.get_template(template_id)
        if not template:
            return False
        
        if review:
            # 切换点赞状态
            review.is_liked = not review.is_liked
            if review.is_liked:
                template.like_count += 1
            else:
                template.like_count = max(0, template.like_count - 1)
        else:
            # 创建新评论并点赞
            review = TemplateReview(
                template_id=template_id,
                user_id=user_id,
                is_liked=True
            )
            self.db.add(review)
            template.like_count += 1
        
        await self.db.commit()
        return review.is_liked
    
    async def get_reviews(
        self,
        template_id: int,
        page: int = 1,
        limit: int = 20
    ) -> List[TemplateReview]:
        """获取模板评论"""
        query = select(TemplateReview).where(
            TemplateReview.template_id == template_id,
            TemplateReview.content != None
        ).order_by(
            TemplateReview.create_datetime.desc()
        ).offset((page - 1) * limit).limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())

