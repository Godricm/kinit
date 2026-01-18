#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_run_node.py
# @IDE            : PyCharm
# @desc           : 工作流节点执行记录模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Text, JSON, Integer, Float, ForeignKey, DateTime
from db.db_base import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
import enum


class NodeRunStatus(str, enum.Enum):
    """节点执行状态"""
    PENDING = "pending"       # 待执行
    RUNNING = "running"       # 运行中
    SUCCEEDED = "succeeded"   # 成功
    FAILED = "failed"         # 失败
    SKIPPED = "skipped"       # 跳过


class WorkflowRunNode(BaseModel):
    """
    工作流节点执行记录模型
    
    记录单个节点的执行详情
    """
    __tablename__ = "wf_workflow_run_nodes"
    __table_args__ = ({'comment': '工作流节点执行记录表'})

    # 关联执行记录
    run_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("wf_workflow_runs.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='执行记录ID'
    )
    
    # 节点信息
    node_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment='节点ID'
    )
    node_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment='节点类型'
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment='节点标题'
    )
    
    # 执行顺序
    index: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment='执行顺序'
    )
    
    # 执行状态
    status: Mapped[str] = mapped_column(
        String(20),
        default=NodeRunStatus.PENDING.value,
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
    
    # 处理过程数据（用于调试）
    process_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        comment='处理过程数据(JSON)'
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
    
    # 执行元数据（如LLM调用的token统计等）
    execution_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        comment='执行元数据(JSON)'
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
    
    # 重试次数
    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment='重试次数'
    )
    
    # 关联关系
    run: Mapped["WorkflowRun"] = relationship(
        "WorkflowRun",
        back_populates="node_runs"
    )
    
    def __repr__(self) -> str:
        return f"<WorkflowRunNode(run_id={self.run_id}, node_id='{self.node_id}', status='{self.status}')>"

