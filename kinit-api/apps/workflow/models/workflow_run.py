#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_run.py
# @IDE            : PyCharm
# @desc           : 工作流执行记录模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Text, JSON, Integer, Float, ForeignKey, DateTime
from db.db_base import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import enum


class WorkflowRunStatus(str, enum.Enum):
    """工作流执行状态"""
    PENDING = "pending"       # 待执行
    RUNNING = "running"       # 运行中
    SUCCEEDED = "succeeded"   # 成功
    FAILED = "failed"         # 失败
    STOPPED = "stopped"       # 已停止


class WorkflowTriggerType(str, enum.Enum):
    """触发类型"""
    MANUAL = "manual"         # 手动触发
    API = "api"               # API调用
    SCHEDULE = "schedule"     # 定时调度
    WEBHOOK = "webhook"       # Webhook触发


class WorkflowRun(BaseModel):
    """
    工作流执行记录模型
    
    记录工作流的每次执行实例
    """
    __tablename__ = "wf_workflow_runs"
    __table_args__ = ({'comment': '工作流执行记录表'})

    # UUID
    uuid: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        nullable=False,
        index=True,
        comment='执行UUID'
    )
    
    # 关联工作流
    workflow_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("wf_workflows.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='工作流ID'
    )
    
    # 执行的版本号
    workflow_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment='执行的工作流版本'
    )
    
    # 执行状态
    status: Mapped[str] = mapped_column(
        String(20),
        default=WorkflowRunStatus.PENDING.value,
        index=True,
        comment='执行状态'
    )
    
    # 输入输出
    inputs: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        comment='输入参数(JSON)'
    )
    outputs: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        comment='输出结果(JSON)'
    )
    
    # 错误信息
    error: Mapped[Optional[str]] = mapped_column(
        Text,
        comment='错误信息'
    )
    
    # 执行统计
    elapsed_time: Mapped[Optional[float]] = mapped_column(
        Float,
        comment='执行耗时(秒)'
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment='总Token消耗'
    )
    total_steps: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment='总执行步骤数'
    )
    
    # 触发信息
    trigger_type: Mapped[str] = mapped_column(
        String(20),
        default=WorkflowTriggerType.MANUAL.value,
        comment='触发类型'
    )
    triggered_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='SET NULL'),
        comment='触发人ID'
    )
    
    # 时间记录
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        comment='开始时间'
    )
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        comment='完成时间'
    )
    
    # 图快照（执行时的graph副本，用于追溯）
    graph_snapshot: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        comment='执行时的图快照'
    )
    
    # 关联关系
    workflow: Mapped["Workflow"] = relationship(
        "Workflow",
        back_populates="runs"
    )
    node_runs: Mapped[List["WorkflowRunNode"]] = relationship(
        "WorkflowRunNode",
        back_populates="run",
        order_by="WorkflowRunNode.started_at",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<WorkflowRun(id={self.id}, workflow_id={self.workflow_id}, status='{self.status}')>"
    
    @property
    def is_completed(self) -> bool:
        """是否已完成（成功、失败或停止）"""
        return self.status in [
            WorkflowRunStatus.SUCCEEDED.value,
            WorkflowRunStatus.FAILED.value,
            WorkflowRunStatus.STOPPED.value
        ]

