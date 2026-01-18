#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow.py
# @IDE            : PyCharm
# @desc           : 工作流 CRUD

from db.dal_base import DalBase
from apps.workflow.models import Workflow
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List


class WorkflowDal(DalBase):
    """工作流数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(WorkflowDal, self).__init__(db, Workflow, None, None)
    
    async def get_by_uuid(self, uuid: str) -> Optional[Workflow]:
        """通过UUID获取工作流"""
        stmt = select(Workflow).where(Workflow.uuid == uuid)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_workflows(
        self, 
        user_id: int, 
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[Workflow]:
        """获取用户的工作流列表"""
        stmt = select(Workflow).where(Workflow.created_by == user_id)
        
        if status:
            stmt = stmt.where(Workflow.status == status)
        
        stmt = stmt.order_by(Workflow.update_datetime.desc())
        stmt = stmt.offset(offset).limit(limit)
        
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
    
    async def publish_version(
        self,
        workflow_id: int,
        user_id: int,
        change_message: str = None
    ) -> int:
        """
        发布新版本
        
        Returns:
            新版本号
        """
        from apps.workflow.crud.workflow_version import WorkflowVersionDal
        
        workflow = await self.get_data(workflow_id)
        if not workflow:
            raise ValueError("工作流不存在")
        
        if not workflow.draft_graph:
            raise ValueError("没有可发布的草稿")
        
        # 新版本号
        new_version = workflow.current_version + 1
        
        # 创建版本记录
        version_dal = WorkflowVersionDal(self.db)
        
        # 将之前的版本标记为非当前
        await version_dal.unset_current_version(workflow_id)
        
        # 创建新版本
        await version_dal.create_data({
            "workflow_id": workflow_id,
            "version": new_version,
            "graph": workflow.draft_graph,
            "environment_vars": workflow.environment_vars,
            "features": workflow.features,
            "change_message": change_message,
            "created_by": user_id,
            "is_current": True
        })
        
        # 更新工作流
        await self.update_data(workflow_id, {
            "current_version": new_version,
            "status": "published"
        })
        
        return new_version

