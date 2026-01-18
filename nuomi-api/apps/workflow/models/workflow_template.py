#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_template.py
# @IDE            : PyCharm
# @desc           : 工作流模板模型

from sqlalchemy import String, Text, Boolean, Integer, ForeignKey, JSON, Float
from sqlalchemy.orm import Mapped, mapped_column
from db.db_base import BaseModel
from typing import Optional, Dict, Any, List
from enum import Enum


class TemplateCategory(str, Enum):
    """模板分类"""
    GENERAL = "general"          # 通用
    CUSTOMER_SERVICE = "customer_service"  # 客服
    DATA_PROCESSING = "data_processing"    # 数据处理
    CONTENT_GENERATION = "content_generation"  # 内容生成
    AUTOMATION = "automation"    # 自动化
    ANALYSIS = "analysis"        # 分析
    INTEGRATION = "integration"  # 集成
    CUSTOM = "custom"            # 自定义


class WorkflowTemplate(BaseModel):
    """
    工作流模板模型
    
    用于保存和分享可重用的工作流模板
    """
    __tablename__ = "wf_workflow_templates"
    __table_args__ = ({'comment': '工作流模板表'})
    
    # 基本信息
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="模板名称")
    description: Mapped[Optional[str]] = mapped_column(Text, comment="模板描述")
    category: Mapped[str] = mapped_column(
        String(50), 
        default=TemplateCategory.GENERAL.value, 
        comment="模板分类"
    )
    tags: Mapped[List[str]] = mapped_column(JSON, default=list, comment="标签列表")
    
    # 模板内容
    graph: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, comment="工作流图")
    features: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, comment="功能配置")
    default_inputs: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, comment="默认输入")
    
    # 元数据
    icon: Mapped[Optional[str]] = mapped_column(String(255), comment="图标URL")
    cover_image: Mapped[Optional[str]] = mapped_column(String(255), comment="封面图片URL")
    readme: Mapped[Optional[str]] = mapped_column(Text, comment="使用说明(Markdown)")
    
    # 版本信息
    version: Mapped[str] = mapped_column(String(50), default="1.0.0", comment="版本号")
    changelog: Mapped[Optional[str]] = mapped_column(Text, comment="更新日志")
    
    # 来源信息
    source_workflow_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("wf_workflows.id", ondelete="SET NULL"),
        comment="来源工作流ID"
    )
    
    # 发布状态
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否公开")
    is_official: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否官方模板")
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否推荐")
    
    # 统计信息
    use_count: Mapped[int] = mapped_column(Integer, default=0, comment="使用次数")
    like_count: Mapped[int] = mapped_column(Integer, default=0, comment="点赞数")
    rating: Mapped[float] = mapped_column(Float, default=0.0, comment="评分")
    rating_count: Mapped[int] = mapped_column(Integer, default=0, comment="评分人数")
    
    # 创建人
    created_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete="SET NULL"),
        comment="创建人ID"
    )


class TemplateReview(BaseModel):
    """
    模板评论
    """
    __tablename__ = "wf_template_reviews"
    __table_args__ = ({'comment': '模板评论表'})
    
    template_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("wf_workflow_templates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="模板ID"
    )
    
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete="CASCADE"),
        nullable=False,
        comment="用户ID"
    )
    
    rating: Mapped[int] = mapped_column(Integer, comment="评分 1-5")
    content: Mapped[Optional[str]] = mapped_column(Text, comment="评论内容")
    is_liked: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否点赞")

