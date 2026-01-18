#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_version.py
# @IDE            : PyCharm
# @desc           : 工作流版本模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Text, JSON, Integer, ForeignKey, Boolean, UniqueConstraint
from db.db_base import BaseModel
from typing import Optional, Dict, Any


class WorkflowVersion(BaseModel):
    """
    工作流版本模型
    
    存储工作流的每个发布版本快照，版本内容不可修改
    """
    __tablename__ = "wf_workflow_versions"
    __table_args__ = (
        UniqueConstraint('workflow_id', 'version', name='uix_workflow_version'),
        {'comment': '工作流版本表'}
    )

    # 关联工作流
    workflow_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("wf_workflows.id", ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='工作流ID'
    )
    
    # 版本号
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment='版本号'
    )
    
    # 版本内容（不可变）
    graph: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        comment='图结构(JSON)'
    )
    
    # 版本配置
    environment_vars: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        comment='环境变量(JSON)'
    )
    features: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        comment='特性配置(JSON)'
    )
    
    # 版本说明
    change_message: Mapped[Optional[str]] = mapped_column(
        String(500),
        comment='版本变更说明'
    )
    
    # 创建者
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='CASCADE'),
        nullable=False,
        comment='发布人ID'
    )
    
    # 是否为当前发布版本
    is_current: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        comment='是否为当前版本'
    )
    
    # 关联关系
    workflow: Mapped["Workflow"] = relationship(
        "Workflow",
        back_populates="versions"
    )
    
    def __repr__(self) -> str:
        return f"<WorkflowVersion(workflow_id={self.workflow_id}, v{self.version})>"

