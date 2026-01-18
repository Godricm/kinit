#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_version.py
# @IDE            : PyCharm
# @desc           : 工作流版本 CRUD

from db.dal_base import DalBase
from apps.workflow.models import WorkflowVersion
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import Optional, List


class WorkflowVersionDal(DalBase):
    """工作流版本数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(WorkflowVersionDal, self).__init__(db, WorkflowVersion, None, None)
    
    async def get_version(
        self, 
        workflow_id: int, 
        version: int
    ) -> Optional[WorkflowVersion]:
        """获取指定版本"""
        stmt = select(WorkflowVersion).where(
            WorkflowVersion.workflow_id == workflow_id,
            WorkflowVersion.version == version
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_current_version(
        self, 
        workflow_id: int
    ) -> Optional[WorkflowVersion]:
        """获取当前版本"""
        stmt = select(WorkflowVersion).where(
            WorkflowVersion.workflow_id == workflow_id,
            WorkflowVersion.is_current == True
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_version_list(
        self, 
        workflow_id: int,
        limit: int = 20,
        offset: int = 0
    ) -> List[WorkflowVersion]:
        """获取版本列表"""
        stmt = select(WorkflowVersion).where(
            WorkflowVersion.workflow_id == workflow_id
        ).order_by(
            WorkflowVersion.version.desc()
        ).offset(offset).limit(limit)
        
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
    
    async def unset_current_version(self, workflow_id: int):
        """取消当前版本标记"""
        stmt = update(WorkflowVersion).where(
            WorkflowVersion.workflow_id == workflow_id,
            WorkflowVersion.is_current == True
        ).values(is_current=False)
        
        await self.db.execute(stmt)

