#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_run.py
# @IDE            : PyCharm
# @desc           : 工作流执行记录 CRUD

from db.dal_base import DalBase
from apps.workflow.models import WorkflowRun, WorkflowRunNode
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List


class WorkflowRunDal(DalBase):
    """工作流执行记录数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(WorkflowRunDal, self).__init__(db, WorkflowRun, None, None)
    
    async def get_by_uuid(self, uuid: str) -> Optional[WorkflowRun]:
        """通过UUID获取执行记录"""
        stmt = select(WorkflowRun).where(WorkflowRun.uuid == uuid)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_workflow_runs(
        self, 
        workflow_id: int,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[WorkflowRun]:
        """获取工作流的执行记录列表"""
        stmt = select(WorkflowRun).where(WorkflowRun.workflow_id == workflow_id)
        
        if status:
            stmt = stmt.where(WorkflowRun.status == status)
        
        stmt = stmt.order_by(WorkflowRun.create_datetime.desc())
        stmt = stmt.offset(offset).limit(limit)
        
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
    
    async def get_node_runs(self, run_id: int) -> List[WorkflowRunNode]:
        """获取执行记录的节点执行详情"""
        stmt = select(WorkflowRunNode).where(
            WorkflowRunNode.run_id == run_id
        ).order_by(WorkflowRunNode.index)
        
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
    
    async def create_node_run(self, data: dict) -> WorkflowRunNode:
        """创建节点执行记录"""
        node_run = WorkflowRunNode(**data)
        self.db.add(node_run)
        await self.db.flush()
        return node_run
    
    async def update_node_run(self, node_run_id: int, data: dict):
        """更新节点执行记录"""
        stmt = select(WorkflowRunNode).where(WorkflowRunNode.id == node_run_id)
        result = await self.db.execute(stmt)
        node_run = result.scalar_one_or_none()
        
        if node_run:
            for key, value in data.items():
                setattr(node_run, key, value)
            await self.db.flush()

