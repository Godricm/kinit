#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow.py
# @IDE            : PyCharm
# @desc           : 工作流主表模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Text, JSON, Integer, ForeignKey, Enum as SQLEnum
from db.db_base import BaseModel
from typing import Optional, List, Dict, Any
import enum


class WorkflowStatus(str, enum.Enum):
    """工作流状态"""
    DRAFT = "draft"           # 草稿
    PUBLISHED = "published"   # 已发布
    ARCHIVED = "archived"     # 已归档


class Workflow(BaseModel):
    """
    工作流模型
    
    存储工作流的基本信息和当前草稿
    """
    __tablename__ = "wf_workflows"
    __table_args__ = ({'comment': '工作流表'})

    # 基本信息
    uuid: Mapped[str] = mapped_column(
        String(36), 
        unique=True, 
        nullable=False, 
        index=True,
        comment='工作流UUID'
    )
    name: Mapped[str] = mapped_column(
        String(255), 
        nullable=False, 
        comment='工作流名称'
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, 
        comment='工作流描述'
    )
    icon: Mapped[Optional[str]] = mapped_column(
        String(255), 
        comment='图标'
    )
    
    # 状态管理
    status: Mapped[str] = mapped_column(
        String(20),
        default=WorkflowStatus.DRAFT.value,
        comment='状态: draft/published/archived'
    )
    current_version: Mapped[int] = mapped_column(
        Integer, 
        default=0, 
        comment='当前发布版本号'
    )
    
    # 草稿内容（编辑中的图结构）
    draft_graph: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON, 
        comment='草稿图结构(JSON)'
    )
    
    # 环境变量和特性配置
    environment_vars: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON, 
        comment='环境变量(JSON)'
    )
    features: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON, 
        comment='特性配置(JSON)'
    )
    
    # 创建者
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete='CASCADE'),
        nullable=False,
        comment='创建人ID'
    )
    
    # 关联关系
    versions: Mapped[List["WorkflowVersion"]] = relationship(
        "WorkflowVersion",
        back_populates="workflow",
        order_by="desc(WorkflowVersion.version)",
        lazy="dynamic"
    )
    runs: Mapped[List["WorkflowRun"]] = relationship(
        "WorkflowRun",
        back_populates="workflow",
        lazy="dynamic"
    )
    
    def __repr__(self) -> str:
        return f"<Workflow(id={self.id}, name='{self.name}', status='{self.status}', v{self.current_version})>"
    
    @property
    def is_published(self) -> bool:
        """是否已发布"""
        return self.status == WorkflowStatus.PUBLISHED.value and self.current_version > 0
    
    @property
    def has_draft_changes(self) -> bool:
        """是否有未发布的草稿变更"""
        return self.draft_graph is not None

