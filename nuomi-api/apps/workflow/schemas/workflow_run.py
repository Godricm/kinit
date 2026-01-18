#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_run.py
# @IDE            : PyCharm
# @desc           : 工作流执行 Schemas

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class WorkflowRunCreate(BaseModel):
    """创建执行"""
    inputs: Optional[Dict[str, Any]] = Field(None, description="输入参数")


class WorkflowRunNodeOut(BaseModel):
    """节点执行输出"""
    id: int
    node_id: str
    node_type: str
    title: str
    index: int
    status: str
    inputs: Optional[Dict[str, Any]]
    outputs: Optional[Dict[str, Any]]
    error: Optional[str]
    elapsed_time: Optional[float]
    execution_metadata: Optional[Dict[str, Any]]
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class WorkflowRunOut(BaseModel):
    """执行记录输出"""
    id: int
    uuid: str
    workflow_id: int
    workflow_version: int
    status: str
    inputs: Optional[Dict[str, Any]]
    outputs: Optional[Dict[str, Any]]
    error: Optional[str]
    elapsed_time: Optional[float]
    total_tokens: int
    total_steps: int
    trigger_type: str
    triggered_by: Optional[int]
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    create_datetime: datetime
    node_runs: Optional[List[WorkflowRunNodeOut]] = None
    
    class Config:
        from_attributes = True


class WorkflowRunListOut(BaseModel):
    """执行记录列表输出"""
    id: int
    uuid: str
    workflow_id: int
    workflow_version: int
    status: str
    elapsed_time: Optional[float]
    total_tokens: int
    total_steps: int
    trigger_type: str
    triggered_by: Optional[int]
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    create_datetime: datetime
    
    class Config:
        from_attributes = True

